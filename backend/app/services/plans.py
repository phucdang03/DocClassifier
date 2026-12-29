"""One locked receipt per plan. Each document commits with its own outcome."""

import hashlib
import hmac
import json
import time
import uuid

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from app.core.config import settings
from app.models import (
    ActionPlan,
    Document,
    DocumentAnnotation,
    DocumentContent,
    Label,
    LabelSet,
    User,
)
from app.services import annotations
from app.services.agent import scope
from app.services.document_labels import set_document_labels
from app.services.documents import clean_filename
from app.services.taxonomy import clean, visible


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def signature(p):
    data = digest([p.id, p.owner_id, p.expires, p.payload])
    return hmac.digest(settings.secret_key.encode(), data.encode(), "sha256").hex()


def receipt(p):
    return hmac.digest(
        settings.secret_key.encode(),
        digest([p.version, p.confirmed, sorted(p.results)]).encode(),
        "sha256",
    ).hex()


def now():
    return int(time.time())


def status(p):
    state = p.state
    if p.expires <= now() and (
        state in ("draft", "confirmed", "running")
        or (state == "partial" and "failed" in p.results.values())
    ):
        state = "expired"
    return dict(
        id=p.id,
        state=state,
        can_undo=can_undo(p),
        version=p.version,
        expires=p.expires,
        confirmed=p.confirmed,
        results=p.results,
        success=list(p.results.values()).count("done"),
        key=receipt(p) if p.confirmed else None,
    )


def locked(db, owner, pid):
    p = db.scalar(
        select(ActionPlan)
        .where(ActionPlan.id == pid, ActionPlan.owner_id == owner)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if p is None:
        raise HTTPException(404, "Không tìm thấy kế hoạch")
    return p


def check(p, version):
    if version != p.version or signature(p) != p.version:
        raise HTTPException(409, "Bản kế hoạch đã đổi. Hãy tạo bản mới.")
    if p.expires <= now():
        raise HTTPException(410, "Đã hết hạn. Hãy tạo bản mới.")


def revision(db, i, sid):
    row = db.get(DocumentAnnotation, (i, sid), populate_existing=True)
    return row.revision if row else 0


def create(db, user, sid, view, *, reversible=False):
    items = {}
    for x in view["items"]:
        if x["state"] != "change":
            continue
        i = x["id"]
        folder = x["after"]["folder"] if "move_document" in x["actions"] else None
        if folder and (folder in {".", ".."} or clean_filename(folder) != folder):
            raise HTTPException(422, "Tên thư mục không hợp lệ")
        target = x["after"]["labels"][-1] if "assign_labels" in x["actions"] else None
        before = x["before"]
        items[str(i)] = dict(
            folder=folder,
            target=target,
            revision=x["revision"],
            original=digest([x["filename"], before["folder"], sorted(before["labels"])]),
            annotation=revision(db, i, sid),
        )
        if reversible:
            if target or not folder:
                raise HTTPException(422, "Chỉ hỗ trợ chuyển thư mục.")
            items[str(i)]["previous"] = before["folder"]
    if not items:
        raise HTTPException(422, "Không có thay đổi để lưu.")
    p = ActionPlan(
        id=uuid.uuid4().hex,
        owner_id=user.id,
        expires=now() + 900,
        state="draft",
        payload=dict(sid=sid, group=digest(view["group"]), label_id=view["target_id"], items=items),
        results={key: "pending" for key in items},
    )
    p.version = signature(p)
    db.add(p)
    db.commit()
    return dict(**status(p), preview=view)


def confirm(db, p, body):
    check(p, body.version)
    chosen = {str(i) for i in body.document_ids}
    if not chosen <= p.payload["items"].keys() or len(chosen) != len(body.document_ids):
        raise HTTPException(422, "Lựa chọn không hợp lệ")
    if p.confirmed and chosen == p.results.keys():
        return status(p)
    if p.state != "draft":
        raise HTTPException(409, "Không thể đổi lựa chọn đã xác nhận.")
    p.confirmed = now()
    p.results = {k: "pending" for k in p.results if k in chosen}
    p.state = "confirmed"
    db.commit()
    return status(p)


def apply_item(db, p, key):
    item = p.payload["items"][key]
    sid = p.payload["sid"]
    user = db.get(User, p.owner_id, with_for_update={"read": True}, populate_existing=True)
    if not user or user.locked:
        return "unavailable"
    doc = db.scalar(
        select(Document)
        .where(Document.id == int(key), *scope(user))
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if not doc:
        return "unavailable"
    group = db.scalar(
        select(LabelSet)
        .where(LabelSet.id == sid, visible(user))
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if not group or digest(group.name) != p.payload["group"]:
        return "changed"
    text = db.scalar(
        select(DocumentContent.text)
        .where(DocumentContent.document_id == doc.id)
        .with_for_update(read=True)
    )
    current = annotations.snapshot(db, doc.id, sid, lock=True)
    if (
        text is None
        or hashlib.sha256(text.encode()).hexdigest() != item["revision"]
        or revision(db, doc.id, sid) != item["annotation"]
        or digest([doc.filename, doc.folder, sorted(x["name"] for x in current)])
        != item["original"]
    ):
        return "changed"
    if item["target"]:
        lid = p.payload["label_id"] or p.created_label
        if lid:
            label = db.get(Label, lid, with_for_update={"read": True}, populate_existing=True)
            if (
                not label
                or label.label_set_id != sid
                or not label.is_active
                or label.name != item["target"]
            ):
                return "changed"
        else:
            if group.owner_id is None and user.role != "admin":
                return "unavailable"
            if any(
                clean(n).casefold() == item["target"].casefold()
                for n in db.scalars(select(Label.name).where(Label.label_set_id == sid))
            ):
                return "changed"
            label = Label(name=item["target"], label_set_id=sid)
            db.add(label)
            db.flush()
            p.created_label = label.id
        ids = [x["label_id"] for x in current]
        set_document_labels(db, doc, [*ids, label.id], user, sid, item["annotation"], commit=False)
    if item["folder"]:
        doc.folder = item["folder"]
    db.flush()
    return "done"


def execute(db, owner, pid, body, *, retry=None):
    attempted = set()
    while True:
        p = locked(db, owner, pid)
        check(p, body.version)
        if (
            p.state not in {"confirmed", "running", "partial", "done"}
            or not p.confirmed
            or not hmac.compare_digest(body.key, receipt(p))
        ):
            raise HTTPException(409, "Cần xác nhận đúng kế hoạch.")
        if retry is not None and p.results.get(retry) != "failed":
            raise HTTPException(409, "Chỉ có thể thử lại tệp lỗi trong kế hoạch đã xác nhận.")
        key = retry or next(
            (k for k, v in p.results.items() if v in ("pending", "failed") and k not in attempted),
            None,
        )
        if key is None:
            return status(p)
        attempted.add(key)
        try:
            with db.begin_nested():
                outcome = apply_item(db, p, key)
                if now() >= p.expires:
                    raise HTTPException(410, "Kế hoạch đã hết hạn.")
        except HTTPException as exc:
            if exc.status_code == 410:
                raise
            outcome = "changed"
        except SQLAlchemyError:
            outcome = "failed"
        p.results = {**p.results, key: outcome}
        states = set(p.results.values())
        p.state = (
            "running" if "pending" in states else ("done" if states == {"done"} else "partial")
        )
        db.commit()
        if retry is not None:
            return status(p)


def can_undo(p):
    return (
        p.state in {"done", "partial"}
        and p.expires > now()
        and "done" in p.results.values()
        and all("previous" in item and not item["target"] for item in p.payload["items"].values())
    )


def undo(db, user, p, body):
    check(p, body.version)
    if not can_undo(p) or not p.confirmed or not hmac.compare_digest(receipt(p), body.key):
        raise HTTPException(409, "Không thể hoàn tác kế hoạch này.")
    restored = {}
    for key in sorted(p.results, key=int):
        if p.results[key] != "done":
            continue
        item = p.payload["items"][key]
        doc = db.scalar(
            select(Document)
            .where(Document.id == int(key), *scope(user))
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        if not doc or doc.folder != item["folder"]:
            raise HTTPException(409, "Thư mục hoặc quyền truy cập đã đổi. Chưa hoàn tác tệp nào.")
        restored[key] = doc
    check(p, body.version)
    for key, doc in restored.items():
        doc.folder = p.payload["items"][key]["previous"]
    p.results = {**p.results, **dict.fromkeys(restored, "undone")}
    p.state = "undone"
    db.commit()
    return status(p)
