from typing import Literal

from fastapi import APIRouter, HTTPException, Response
from pydantic import Field
from sqlalchemy import select

from app.api.deps import CurrentUser, DbSession
from app.api.routes.agent import Plan, preview
from app.models import ActionPlan, Label
from app.services import plans
from app.services.agent import Id, Name, Session, Stop, Strict
from app.services.conversation import Source
from app.services.taxonomy import require_set

router = APIRouter(prefix="/plans", tags=["plans"])


class Version(Strict):
    version: str = Field(pattern="^[0-9a-f]{64}$")


class Confirm(Version):
    document_ids: list[Id] = Field(min_length=1, max_length=10)


class Execute(Version):
    key: str = Field(pattern="^[0-9a-f]{64}$")


@router.post("", status_code=201)
def draft(body: Plan, db: DbSession, user: CurrentUser, response: Response):
    response.headers["Cache-Control"] = "no-store"
    try:
        view = preview(Session(db, user), body)
    except Stop as e:
        raise HTTPException(422, "Không thể lập kế hoạch. Hãy thu hẹp yêu cầu.") from e
    return plans.create(db, user, body.label_set_id, view)


@router.get("")
def recent(db: DbSession, user: CurrentUser, response: Response):
    response.headers["Cache-Control"] = "no-store"
    return [
        plans.status(p)
        for p in db.scalars(
            select(ActionPlan)
            .where(ActionPlan.owner_id == user.id)
            .order_by(ActionPlan.expires.desc(), ActionPlan.id)
            .limit(30)
        )
    ]


@router.get("/{pid}")
def detail(pid: str, db: DbSession, user: CurrentUser, response: Response):
    response.headers["Cache-Control"] = "no-store"
    return plans.status(plans.locked(db, user.id, pid))


@router.post("/{pid}/confirm")
def confirm(pid: str, body: Confirm, db: DbSession, user: CurrentUser):
    return plans.confirm(db, plans.locked(db, user.id, pid), body)


@router.post("/{pid}/cancel")
def cancel(pid: str, db: DbSession, user: CurrentUser):
    p = plans.locked(db, user.id, pid)
    if p.state not in ("draft", "confirmed", "cancelled"):
        raise HTTPException(409, "Đã bắt đầu thực hiện.")
    p.state = "cancelled"
    p.confirmed = None
    db.commit()
    return plans.status(p)


@router.post("/{pid}/retry/{document_id}")
def retry(pid: str, document_id: int, body: Execute, db: DbSession, user: CurrentUser):
    return plans.execute(db, user.id, pid, body, retry=str(document_id))


@router.post("/{pid}/execute")
def execute(pid: str, body: Execute, db: DbSession, user: CurrentUser):
    return plans.execute(db, user.id, pid, body)


class Move(Strict):
    label_set_id: Id
    folder: Name
    document_ids: list[Id] = Field(min_length=1, max_length=10)


@router.post("/organize", status_code=201)
def organize(body: Move, db: DbSession, user: CurrentUser, response: Response):
    response.headers["Cache-Control"] = "no-store"
    request = Plan(query="Sắp xếp", **body.model_dump())
    try:
        view = preview(Session(db, user), request, selected=True)
    except Stop as exc:
        raise HTTPException(422, "Hãy chọn ít tài liệu hơn.") from exc
    return plans.create(db, user, body.label_set_id, view, reversible=True)


@router.post("/{pid}/undo")
def undo(pid: str, body: Execute, db: DbSession, user: CurrentUser):
    return plans.undo(db, user, plans.locked(db, user.id, pid), body)


class ConversationPlan(Strict):
    label_set_id: Id
    label_id: Id
    name: Name
    kind: Literal["label", "folder"]
    sources: list[Source] = Field(min_length=1, max_length=4)


@router.post("/conversation", status_code=201)
def conversation_plan(body: ConversationPlan, db: DbSession, user: CurrentUser, response: Response):
    response.headers["Cache-Control"] = "no-store"
    require_set(db, body.label_set_id, user)
    label = db.scalar(
        select(Label).where(
            Label.id == body.label_id, Label.label_set_id == body.label_set_id, Label.is_active
        )
    )
    if not label or label.name != body.name:
        raise HTTPException(409, "Nhãn đã đổi. Hãy hỏi lại.")
    versions = {ref.id: ref.revision for ref in body.sources}
    if len(versions) != len(body.sources):
        raise HTTPException(422, "Tài liệu bị lặp.")
    move = body.kind == "folder"
    request = Plan(
        query="Hội thoại",
        label_set_id=body.label_set_id,
        document_ids=list(versions),
        label=None if move else label.name,
        folder=label.name if move else None,
    )
    try:
        view = preview(Session(db, user), request, selected=True)
    except Stop as exc:
        raise HTTPException(422, "Hãy chọn ít tài liệu hơn.") from exc
    if not move and view["target_id"] != label.id:
        raise HTTPException(409, "Cần kiểm tra lại nhãn.")
    for item in view["items"]:
        if versions[item["id"]] != item["revision"] or (
            move and label.name not in item["before"]["labels"]
        ):
            raise HTTPException(409, "Nội dung hoặc nhãn đã thay đổi. Hãy hỏi lại.")
    return plans.create(db, user, body.label_set_id, view, reversible=move)
