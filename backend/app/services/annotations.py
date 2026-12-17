"""All writers lock the document first. The caller owns the transaction."""

from datetime import datetime, timezone
from hashlib import sha256
from typing import get_args

from fastapi import HTTPException
from sqlalchemy import and_, func, select
from sqlalchemy.orm import Session

from app.models import (
    AnnotationEvent,
    Document,
    DocumentAnnotation,
    DocumentContent,
    DocumentLabel,
    Label,
    LabelSet,
    Prediction,
    User,
)
from app.schemas.annotation import AnnotationOut, Status

LOCKED = {"completed", "approved"}


def require_set(db: Session, sid: int):
    if db.get(LabelSet, sid) is None:
        raise HTTPException(404, "Không tìm thấy bộ nhãn")


def check_revision(row: DocumentAnnotation | None, expected: int):
    if (row.revision if row else 0) != expected:
        raise HTTPException(409, "Phiên bản đã thay đổi. Hãy tải lại kết quả gán nhãn.")


def snapshot(db: Session, doc_id: int, sid: int, *, lock=False) -> list[dict]:
    stmt = (
        select(DocumentLabel.label_id, Label.name, DocumentLabel.source, DocumentLabel.labeled_by)
        .join(Label, Label.id == DocumentLabel.label_id)
        .where(DocumentLabel.document_id == doc_id, Label.label_set_id == sid)
        .order_by(Label.id)
    )
    if lock:
        stmt = stmt.with_for_update(read=True, of=Label)
    return [dict(row) for row in db.execute(stmt).mappings()]


def view(doc_id: int, sid: int, row: DocumentAnnotation | None, labels: list[dict]):
    if row is None:
        return AnnotationOut(
            document_id=doc_id, label_set_id=sid, status="pending", revision=0, labels=labels
        )
    return AnnotationOut(
        **{k: getattr(row, k) for k in AnnotationOut.model_fields if k != "labels"}, labels=labels
    )


def record(
    db: Session,
    row: DocumentAnnotation,
    action: str,
    actor: int | None,
    labels: list[dict],
    note: str | None = None,
    prediction_id: int | None = None,
):
    row.revision += 1
    row.updated_at = datetime.now(timezone.utc)
    db.add(
        AnnotationEvent(
            annotation=row,
            revision=row.revision,
            status=row.status,
            actor_id=actor,
            action=action,
            prediction_id=prediction_id,
            occurred_at=row.updated_at,
            note=note,
            labels=labels,
            confirmed_empty=row.confirmed_empty,
        )
    )


def draft(
    db: Session,
    doc_id: int,
    sid: int,
    actor: int | None,
    labels: list[dict],
    action: str,
    *,
    note: str | None = None,
    new_import=False,
):
    # New CMU documents cannot already have an annotation. Avoid one SELECT per movie.
    row = None if new_import else db.get(DocumentAnnotation, (doc_id, sid))
    if row is None:
        row = DocumentAnnotation(document_id=doc_id, label_set_id=sid, revision=0)
        db.add(row)
    if row.status in LOCKED and action != "reopened":
        raise HTTPException(409, "Nhãn đang chờ duyệt hoặc đã duyệt. Cần mở lại trước khi sửa.")
    row.status = "in_progress"
    if action in {"labels_changed", "label_removed"}:
        row.annotated_by = actor
    row.completed_by = row.completed_at = row.reviewed_by = row.reviewed_at = row.review_note = None
    row.confirmed_empty = False
    record(db, row, action, actor, labels, note)
    return row


def transition(
    db: Session,
    doc: Document,
    sid: int,
    user: User,
    action: str,
    expected: int,
    *,
    note: str | None = None,
    confirm_empty: bool = False,
    prediction_id: int | None = None,
):
    require_set(db, sid)
    if doc.status != "extracted":
        raise HTTPException(409, "Chỉ xử lý gán nhãn khi đã trích xuất xong")
    row = db.get(DocumentAnnotation, (doc.id, sid))
    check_revision(row, expected)
    before = row.status if row else "pending"
    labels = snapshot(db, doc.id, sid, lock=True)
    now = datetime.now(timezone.utc)
    if action in {"approve", "reject", "reopen"} and user.role != "admin":
        raise HTTPException(403, "Cần quyền admin")
    if action == "start" and before in {"pending", "rejected"}:
        row = draft(db, doc.id, sid, user.id, labels, "started")
    elif action == "submit" and before in {"pending", "in_progress", "rejected"}:
        if confirm_empty != (not labels):
            raise HTTPException(
                422, "Chỉ đặt confirm_empty=true khi đã kiểm tra và không có nhãn phù hợp"
            )
        if row is None:
            row = DocumentAnnotation(document_id=doc.id, label_set_id=sid, revision=0)
            db.add(row)
        row.status = "completed"
        row.completed_at = now
        row.completed_by = user.id
        row.confirmed_empty = confirm_empty
        row.reviewed_at = row.reviewed_by = row.review_note = None
        record(db, row, "submitted", user.id, labels, note, prediction_id)
    elif action in {"approve", "reject"} and before == "completed":
        if user.id in {row.completed_by, row.annotated_by} or any(
            x["labeled_by"] == user.id for x in labels
        ):
            raise HTTPException(403, "Người gửi hoặc gán nhãn không thể tự duyệt")
        if action == "approve":
            submission = db.get(AnnotationEvent, (doc.id, sid, row.revision))
            if submission and submission.prediction_id is not None:
                prediction = db.get(Prediction, submission.prediction_id)
                content = db.get(DocumentContent, doc.id)
                if (
                    not content
                    or sha256(content.text.encode()).hexdigest() != prediction.text_sha256
                ):
                    raise HTTPException(409, "Nội dung đã đổi, cần trả lại và dự đoán lại")
        row.status = "approved" if action == "approve" else "rejected"
        row.reviewed_by = user.id
        row.reviewed_at = now
        row.review_note = note
        record(db, row, row.status, user.id, labels, note)
    elif action == "reopen" and before in LOCKED:
        row = draft(db, doc.id, sid, user.id, labels, "reopened", note=note)
    else:
        raise HTTPException(409, f"Không thể thực hiện {action} khi trạng thái là {before}")
    response = view(doc.id, sid, row, labels)
    db.commit()
    return response


def scoped_documents(sid: int, user: User):
    a = DocumentAnnotation
    stmt = (
        select(
            Document.id.label("document_id"),
            Document.filename,
            func.coalesce(a.status, "pending").label("status"),
            func.coalesce(a.revision, 0).label("revision"),
            func.coalesce(a.confirmed_empty, False).label("confirmed_empty"),
            a.updated_at,
            a.completed_by,
        )
        .outerjoin(a, and_(Document.id == a.document_id, a.label_set_id == sid))
        .where(Document.status == "extracted")
    )
    if user.role != "admin":
        stmt = stmt.where(Document.owner_id == user.id)
    return stmt.subquery()


def progress(db: Session, sid: int, user: User) -> dict:
    q = scoped_documents(sid, user).c
    counts = dict.fromkeys(get_args(Status), 0)
    empty = 0
    for state, confirmed, count in db.execute(
        select(q.status, q.confirmed_empty, func.count()).group_by(q.status, q.confirmed_empty)
    ):
        counts[state] += count
        if state == "approved" and confirmed:
            empty += count
    return dict(label_set_id=sid, total=sum(counts.values()), approved_empty=empty, **counts)
