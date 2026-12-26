from fastapi import APIRouter, HTTPException, Response
from pydantic import Field
from sqlalchemy import select

from app.api.deps import CurrentUser, DbSession
from app.api.routes.agent import Plan, preview
from app.models import ActionPlan
from app.services import plans
from app.services.agent import Id, Session, Stop, Strict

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
