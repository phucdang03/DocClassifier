"""Read-only assistant. Plans are ephemeral and have no execution route."""

import re

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import Field
from sqlalchemy import select

from app.api.deps import CurrentUser, DbSession
from app.docclassifier_core.planning import preview_changes
from app.models import DocumentLabel, Label
from app.services import conversation, synthesis
from app.services.agent import Id, Name, Session, Stop, Strict
from app.services.taxonomy import clean

router = APIRouter(prefix="/agent", tags=["agent"])


class Call(Strict):
    name: Name
    arguments: dict = Field(default_factory=dict)


class Calls(Strict):
    calls: list[Call] = Field(min_length=1, max_length=32)


class Plan(Strict):
    query: Name
    label_set_id: Id = 1
    label: Name | None = None
    folder: Name | None = None
    document_ids: list[Id] = Field(default_factory=list, max_length=10)


REASONS = {
    "tool": "Chỉ cho phép tìm, đọc và liệt kê nhãn.",
    "duplicate": "Đã dừng yêu cầu lặp.",
    "step_limit": "Đã đạt giới hạn số bước. Hãy chọn ít tệp hơn.",
    "timeout": "Đã hết thời gian xử lý.",
    "cost": "Đã hết ngân sách.",
}


def respond(session, response, task):
    response.headers["Cache-Control"] = "no-store"
    try:
        return dict(result=task(), trace=session.trace, stop=None)
    except Stop as e:
        return dict(result=None, trace=session.trace, stop=str(e), reason=REASONS[str(e)])


@router.post("/tools")
def tools(body: Calls, db: DbSession, user: CurrentUser, response: Response):
    s = Session(db, user)
    return respond(s, response, lambda: [s.call(x.name, x.arguments) for x in body.calls])


def interpret(body):
    """Parse supported Vietnamese templates only from the user's own request."""
    text = body.query.rstrip(".?")
    command = re.fullmatch(r"gán nhãn (.+?) rồi chuyển (?:các )?(.+?) vào thư mục (.+)", text, re.I)
    move = re.fullmatch(r"chuyển (?:các )?(.+?) vào thư mục (.+)", text, re.I)
    assign = re.fullmatch(
        r"(?:tạo nhãn (.+?) và gán cho|gán nhãn (.+?) cho) (?:các )?(.+)", text, re.I
    )
    if not (command or move or assign):
        return body, False
    if body.label or body.folder:
        raise HTTPException(422, "Dùng câu lệnh hoặc các ô đích riêng để tránh nhầm lẫn.")
    label = None
    folder = None
    if command:
        label, query, folder = command.groups()
    elif move:
        query, folder = move.groups()
    else:
        first, second, query = assign.groups()
        label = first or second
    exact = re.fullmatch(r"tệp #?([1-9][0-9]{0,17})", query, re.I)
    ids = body.document_ids
    if exact:
        number = int(exact[1])
        if ids and ids != [number]:
            raise HTTPException(422, "Tệp trong câu lệnh khác lựa chọn hiện tại.")
        ids = [number]
    return body.model_copy(
        update=dict(query=query, label=label, folder=folder, document_ids=ids)
    ), bool(exact)


def preview(s, body, *, selected=False):
    body, exact = (body, True) if selected else interpret(body)
    query = re.sub(r"^(?:hãy\s+)?(?:tìm|đọc|xem)\s+", "", body.query, flags=re.I)
    if re.match(r"^(?:hãy\s+)?(?:xóa|xoá|delete|purge|thực thi|chia sẻ)\b", query, re.I):
        raise Stop("tool")
    ids = list(dict.fromkeys(body.document_ids))
    more = False
    if not ids:
        found = s.call("search_documents", dict(query=query))
        ids = [x["id"] for x in found["matches"]]
        more = found["more"]
    group = s.call("list_labels", dict(label_set_id=body.label_set_id))
    target = clean(body.label) if body.label else None
    folder = clean(body.folder) if body.folder else None
    if any(x and len(x) > 100 for x in (target, folder)):
        raise HTTPException(422, "Tên quá dài sau khi chuẩn hóa")
    label = next(
        (x for x in group["labels"] if target and clean(x["name"]).casefold() == target.casefold()),
        None,
    )
    if label:
        if not label["active"]:
            raise HTTPException(409, "Nhãn đã tắt. Hãy chọn nhãn khác.")
        target = label["name"]
    if target and not label and not group["can_create"]:
        raise HTTPException(403, "Chọn nhãn có sẵn hoặc dùng bộ nhãn cá nhân để đề xuất nhãn mới.")
    items = []
    for i in ids:
        doc = s.call("get_document_content", dict(document_id=i, query=None if exact else query))
        current = list(
            s.db.scalars(
                select(Label.name)
                .join(DocumentLabel)
                .where(DocumentLabel.document_id == i, Label.label_set_id == body.label_set_id)
                .order_by(Label.name)
            )
        )
        changes = preview_changes(
            current,
            doc["folder"],
            matches=doc["matches"],
            targets=[target] if target else [],
            folder=folder,
        )
        items.append(dict(**doc, **changes))
    create = (
        target
        if target and not label and any("assign_labels" in x["actions"] for x in items)
        else None
    )
    return dict(
        target_id=label["id"] if label else None,
        group=group["name"],
        items=items,
        more=more,
        create_label=create,
    )


@router.post("/preview")
def plan(body: Plan, db: DbSession, user: CurrentUser, response: Response):
    s = Session(db, user)
    return respond(s, response, lambda: preview(s, body))


class Dialogue(conversation.Turn):
    approval: synthesis.Approval | None = None


@router.post("/conversation")
def conversation_turn(
    body: Dialogue, db: DbSession, user: CurrentUser, request: Request, response: Response
):
    response.headers["Cache-Control"] = "no-store"
    turn = conversation.Turn.model_validate(body.model_dump(exclude={"approval"}))
    result = conversation.respond(db, user, turn, getattr(request.app.state, "encoder", None))
    return synthesis.prepare(db, user, turn, result, body.approval)
