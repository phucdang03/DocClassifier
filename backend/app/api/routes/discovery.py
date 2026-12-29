from hashlib import sha256
from typing import Annotated

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, Field, PositiveInt
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.api.deps import CurrentUser, DbSession
from app.models import DocumentAnnotation, DocumentContent, Label, LabelSet, User
from app.services import adaptive, annotations, discovery, document_labels, documents
from app.services.taxonomy import clean, ensure_unique, require_set

router = APIRouter()
path = "/{document_id}/discovery/{label_set_id}"


def snapshot(db, user, doc_id, sid, *, lock=False):
    doc = documents.get_accessible_document(db, user, doc_id, for_update=lock)
    group = require_set(db, sid, user)
    if lock:
        # Taxonomy writers take the set lock before touching any label.
        if group.owner_id is not None:
            require_set(db, sid, user, write=True)
        else:
            db.scalar(select(LabelSet.id).where(LabelSet.id == sid).with_for_update(read=True))
    stmt = select(DocumentContent.text).where(DocumentContent.document_id == doc.id)
    text = db.scalar(stmt.with_for_update() if lock else stmt)
    if doc.status != "extracted" or text is None:
        raise HTTPException(409, "Hãy chờ trích xuất văn bản hoàn tất.")
    fingerprint = sha256(f"{doc.id}:{sid}:{len(text)}:{text}".encode())
    available = select(Label).where(Label.label_set_id == sid, Label.is_active).order_by(Label.id)
    labels = db.scalars(available.with_for_update(read=True) if lock else available).all()
    for label in labels:
        fingerprint.update(repr((label.id, label.name, label.description)).encode())
    return doc, group, text, fingerprint.hexdigest(), labels


@router.get(path)
def explore(
    document_id: int, label_set_id: int, db: DbSession, user: CurrentUser, response: Response
):
    _, _, text, version, labels = snapshot(db, user, document_id, label_set_id)
    annotation = db.get(DocumentAnnotation, (document_id, label_set_id))
    response.headers["Cache-Control"] = "no-store"
    return dict(
        version=version,
        revision=annotation.revision if annotation else 0,
        phrases=discovery.phrases(text),
        matches=discovery.rank(text, labels),
        truncated=len(text) > discovery.LIMIT,
    )


Name = Annotated[str, Field(min_length=1, max_length=100)]


class Destination(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: PositiveInt
    version: str = Field(min_length=64, max_length=64)
    revision: int = Field(ge=0)


class Confirmation(BaseModel):
    model_config = ConfigDict(extra="forbid")
    version: str = Field(min_length=64, max_length=64)
    expected_revision: int = Field(ge=0)
    label_ids: list[PositiveInt] = Field(default_factory=list, max_length=3)
    names: list[Name] = Field(default_factory=list, max_length=3)
    new_set: Name | None = None
    destination: Destination | None = None


def valid_name(value):
    name = clean(value)
    if not 1 <= len(name) <= 100:
        raise HTTPException(422, "Tên cần có từ 1 đến 100 ký tự.")
    return name


@router.post(path)
def confirm(
    document_id: int, label_set_id: int, data: Confirmation, db: DbSession, user: CurrentUser
):
    doc, group, text, version, labels = snapshot(db, user, document_id, label_set_id, lock=True)
    if version != data.version:
        raise HTTPException(409, "Văn bản hoặc bộ nhãn đã thay đổi. Hãy tải lại và khám phá lại.")
    sid = group.id
    annotations.check_revision(db.get(DocumentAnnotation, (doc.id, sid)), data.expected_revision)
    if not data.names and not data.label_ids:
        raise HTTPException(422, "Chọn ít nhất một gợi ý.")
    if data.names and len(data.names) > len(discovery.phrases(text)):
        raise HTTPException(422, "Không đủ gợi ý từ văn bản.")
    if data.label_ids and not set(data.label_ids) <= {
        m["label_id"] for m in discovery.rank(text, labels)
    }:
        raise HTTPException(409, "Danh sách nhãn đã thay đổi. Hãy khám phá lại.")
    try:
        if dest := data.destination:
            if (
                data.new_set is not None
                or data.label_ids
                or not data.names
                or group.owner_id is not None
            ):
                raise HTTPException(422, "Chỉ chuyển cụm từ từ bộ chung sang bộ cá nhân.")
            sid = dest.id
            _, target, _, target_version, _ = snapshot(db, user, doc.id, sid, lock=True)
            if target.owner_id != user.id:
                raise HTTPException(403, "Hãy chọn bộ cá nhân của bạn.")
            if target_version != dest.version:
                raise HTTPException(409, "Bộ đích đã thay đổi. Hãy kiểm tra và chọn lại bộ đích.")
            annotations.check_revision(db.get(DocumentAnnotation, (doc.id, sid)), dest.revision)
        elif data.new_set is not None:
            if not data.names or data.label_ids or group.owner_id is not None:
                raise HTTPException(422, "Chỉ lưu cụm từ vào bộ cá nhân mới.")
            name = valid_name(data.new_set)
            db.scalar(select(User.id).where(User.id == user.id).with_for_update(key_share=True))
            ensure_unique(db, select(LabelSet.name).where(LabelSet.owner_id == user.id), name)
            target = LabelSet(name=name, owner_id=user.id)
            db.add(target)
            db.flush()
            sid = target.id
        elif data.names:
            if group.owner_id is None:
                raise HTTPException(403, "Hãy chọn hoặc tạo bộ cá nhân để lưu cụm từ.")
        ids = {row["label_id"] for row in document_labels.list_document_labels(db, doc.id, sid)}
        ids.update(data.label_ids)
        for raw in data.names:
            name = valid_name(raw)
            ensure_unique(db, select(Label.name).where(Label.label_set_id == sid), name)
            label = Label(name=name, label_set_id=sid)
            db.add(label)
            db.flush()
            ids.add(label.id)
        if len(ids) > 200:
            raise HTTPException(422, "Tối đa 200 nhãn cho mỗi bộ trên một tài liệu.")
        document_labels.set_document_labels(db, doc, sorted(ids), user, sid, commit=False)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Tên đã tồn tại. Hãy kiểm tra lại bộ nhãn.")
    return {"label_set_id": sid}


@router.get(path + "/adaptive")
def combined(
    document_id: int,
    label_set_id: int,
    db: DbSession,
    user: CurrentUser,
    request: Request,
    response: Response,
    history: bool = False,
):
    doc, group, text, _, labels = snapshot(db, user, document_id, label_set_id)
    annotation = db.get(DocumentAnnotation, (doc.id, group.id))
    response.headers["Cache-Control"] = "no-store"
    examples = adaptive.recent(db, user.id, group.id, doc.id) if history else None
    return dict(
        revision=annotation.revision if annotation else 0,
        **adaptive.suggest(
            db, group, text, labels, getattr(request.app.state, "encoder", None), examples
        ),
    )
