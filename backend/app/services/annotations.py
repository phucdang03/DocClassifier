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
    TrainingContribution,
    User,
)
from app.schemas.annotation import AnnotationOut, ReviewResult, Status
from app.services import contributions
from app.services.taxonomy import require_set

REOPENABLE = {"completed", "approved"}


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


def view(db: Session, doc_id: int, sid: int, row: DocumentAnnotation | None, labels: list[dict]):
    if row is None:
        return AnnotationOut(
            document_id=doc_id, label_set_id=sid, status="pending", revision=0, labels=labels
        )
    return AnnotationOut(
        **{k: getattr(row, k) for k in AnnotationOut.model_fields if hasattr(row, k)},
        labels=labels,
        **contributions.owner_state(db, doc_id, sid),
    )


def record(
    db: Session,
    row: DocumentAnnotation,
    action: str,
    actor: int | None,
    labels: list[dict],
    note: str | None = None,
    prediction_id: int | None = None,
    shared_text_sha256: str | None = None,
    reviewed: AnnotationEvent | None = None,
):
    row.revision += 1
    row.updated_at = datetime.now(timezone.utc)
    db.add(
        AnnotationEvent(
            annotation=row,
            revision=row.revision,
            status=action if reviewed else row.status,
            actor_id=actor,
            action=action,
            shared_text_sha256=shared_text_sha256,
            prediction_id=prediction_id,
            occurred_at=row.updated_at,
            note=note,
            labels=labels,
            confirmed_empty=reviewed.confirmed_empty if reviewed else row.confirmed_empty,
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
    prediction_id: int | None = None,
):
    # New CMU documents cannot already have an annotation. Avoid one SELECT per movie.
    row = None if new_import else db.get(DocumentAnnotation, (doc_id, sid))
    if row is None:
        row = DocumentAnnotation(document_id=doc_id, label_set_id=sid, revision=0)
        db.add(row)
    if action in {"label_removed", "label_renamed"} and contributions.active(db, doc_id, sid):
        raise HTTPException(409, "Nhãn thuộc bản đã chia sẻ. Hãy tắt nhãn để giữ dữ liệu.")
    row.status = "in_progress"
    if action in {"labels_changed", "label_removed", "feedback_saved"}:
        row.annotated_by = actor
    row.completed_by = row.completed_at = row.reviewed_by = row.reviewed_at = row.review_note = None
    row.confirmed_empty = False
    record(db, row, action, actor, labels, note, prediction_id)
    return row


def shared_submissions(sid: int, admin: User):
    """Only the shared revision, even if the owner has subsequently edited private labels."""
    a, e = TrainingContribution, AnnotationEvent
    return (
        select(e.document_id, e.revision)
        .join(
            a,
            and_(
                a.document_id == e.document_id,
                a.label_set_id == e.label_set_id,
                a.revision == e.revision,
            ),
        )
        .join(Document, Document.id == a.document_id)
        .where(
            a.label_set_id == sid,
            a.status == "completed",
            a.withdrawn_at.is_(None),
            e.action == "submitted",
            e.shared_text_sha256.is_not(None),
            e.actor_id == Document.owner_id,
            Document.owner_id != admin.id,
            Document.trashed_at.is_(None),
            Document.status == "extracted",
        )
    )


def review_document(db: Session, admin: User, doc_id: int, sid: int):
    """Serialize the read or decision against owner edits. No general admin access."""
    if admin.role != "admin":
        raise HTTPException(403, "Cần quyền admin")
    scope = shared_submissions(sid, admin).where(Document.id == doc_id)
    doc = db.scalar(
        scope.with_only_columns(Document, maintain_column_froms=True).with_for_update(of=Document)
    )
    if doc is None:
        raise HTTPException(404, "Không tìm thấy bản gửi duyệt")
    return doc


def shared_content(db: Session, doc: Document, sid: int, revision: int):
    event = db.get(AnnotationEvent, (doc.id, sid, revision))
    if (
        not event
        or not event.shared_text_sha256
        or event.actor_id != doc.owner_id
        or event.action != "submitted"
    ):
        raise HTTPException(404, "Không tìm thấy bản gửi duyệt")
    content = db.get(DocumentContent, doc.id)
    if not content or sha256(content.text.encode()).hexdigest() != event.shared_text_sha256:
        raise HTTPException(409, "Văn bản đã thay đổi. Chủ kho cần gửi lại.")
    return event, content.text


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
    share_for_training: bool = False,
    prediction_id: int | None = None,
):
    group = require_set(db, sid, user)
    if group.owner_id is not None and action == "submit":
        raise HTTPException(403, "Bộ nhãn riêng không dùng để huấn luyện chung")
    if action != "withdraw" and doc.status != "extracted":
        raise HTTPException(409, "Chỉ xử lý gán nhãn khi đã trích xuất xong")
    row = db.get(DocumentAnnotation, (doc.id, sid))
    before = row.status if row else "pending"
    now = datetime.now(timezone.utc)
    if action in {"approve", "reject"}:
        if user.role != "admin" or user.id == doc.owner_id:
            raise HTTPException(403, "Cần Admin độc lập")
        grant = contributions.pending(db, doc.id, sid)
        if grant.revision != expected:
            raise HTTPException(409, "Bản gửi đã thay đổi, hãy tải lại.")
        submission, _ = shared_content(db, doc, sid, grant.revision)
        if user.id in {submission.actor_id, *(x["labeled_by"] for x in submission.labels)}:
            raise HTTPException(403, "Người gửi hoặc gán nhãn không thể tự duyệt")
        grant.status = "approved" if action == "approve" else "rejected"
        # Keep 0012 progress fields only while they still describe the personal revision.
        if row.revision == grant.revision:
            row.status = grant.status
            row.reviewed_by = user.id
            row.reviewed_at = now
            row.review_note = note
        record(db, row, grant.status, user.id, submission.labels, note, reviewed=submission)
        grant.decision_revision = row.revision
        result = ReviewResult(document_id=doc.id, revision=grant.revision, status=grant.status)
        db.commit()
        return result

    if user.id != doc.owner_id:
        raise HTTPException(404, "Không tìm thấy tài liệu")
    check_revision(row, expected)
    labels = snapshot(db, doc.id, sid, lock=True)
    if action == "start" and before in {"pending", "rejected"}:
        row = draft(db, doc.id, sid, user.id, labels, "started")
    elif action == "submit":
        if contributions.active(db, doc.id, sid):
            raise HTTPException(409, "Đã có bản chia sẻ. Hãy rút quyền trước khi gửi bản khác.")
        if row and not prediction_id:
            previous = db.get(AnnotationEvent, (doc.id, sid, row.revision))
            if previous and previous.action == "feedback_saved":
                prediction_id = previous.prediction_id
        if not share_for_training:
            raise HTTPException(422, "Cần đồng ý trước khi gửi duyệt")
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
        content = db.get(DocumentContent, doc.id)
        if not content:
            raise HTTPException(409, "Thiếu văn bản để gửi duyệt")
        record(
            db,
            row,
            "submitted",
            user.id,
            labels,
            note,
            prediction_id,
            shared_text_sha256=sha256(content.text.encode()).hexdigest(),
        )
        db.flush()
        db.add(
            TrainingContribution(
                document_id=doc.id, label_set_id=sid, revision=row.revision, status="completed"
            )
        )
    elif action == "reopen" and before in REOPENABLE:
        grant = contributions.active(db, doc.id, sid)
        if grant:
            grant.status = "reopened"
        row = draft(db, doc.id, sid, user.id, labels, "reopened", note=note)
    elif action == "withdraw":
        contributions.withdraw(db, doc.id, sid)
        row = draft(db, doc.id, sid, user.id, labels, "withdrawn")
    else:
        raise HTTPException(409, f"Không thể thực hiện {action} khi trạng thái là {before}")
    db.flush()
    response = view(db, doc.id, sid, row, labels)
    db.commit()
    return response


def scoped_documents(sid: int, user: User):
    # Progress describes the shared copy while a grant is active. Personal edits
    # advance the owner's revision, but must not make that copy disappear.
    a, grant, event = DocumentAnnotation, TrainingContribution, AnnotationEvent
    stmt = (
        select(
            Document.id.label("document_id"),
            Document.filename,
            func.coalesce(grant.status, a.status, "pending").label("status"),
            func.coalesce(a.revision, 0).label("revision"),
            func.coalesce(event.confirmed_empty, a.confirmed_empty, False).label("confirmed_empty"),
            a.updated_at,
            func.coalesce(event.actor_id, a.completed_by).label("completed_by"),
        )
        .outerjoin(a, and_(Document.id == a.document_id, a.label_set_id == sid))
        .outerjoin(
            grant,
            and_(
                grant.document_id == a.document_id,
                grant.label_set_id == a.label_set_id,
                grant.withdrawn_at.is_(None),
                grant.status.in_(contributions.ACTIVE),
            ),
        )
        .outerjoin(
            event,
            and_(
                event.document_id == grant.document_id,
                event.label_set_id == grant.label_set_id,
                event.revision == grant.revision,
            ),
        )
        .where(
            Document.trashed_at.is_(None),
            Document.status == "extracted",
            Document.owner_id == user.id,
        )
    )
    return stmt.subquery()


def progress(db: Session, sid: int, user: User) -> dict:
    q = scoped_documents(sid, user).c
    counts = dict.fromkeys(get_args(Status), 0)
    has_label = (
        select(DocumentLabel.document_id)
        .join(Label, Label.id == DocumentLabel.label_id)
        .where(DocumentLabel.document_id == q.document_id, Label.label_set_id == sid)
        .exists()
    )
    empty = labeled = 0
    for state, confirmed, count, assigned in db.execute(
        select(q.status, q.confirmed_empty, func.count(), func.count().filter(has_label)).group_by(
            q.status, q.confirmed_empty
        )
    ):
        labeled += assigned
        counts[state] += count
        if state == "approved" and confirmed:
            empty += count
    return dict(
        label_set_id=sid,
        total=sum(counts.values()),
        approved_empty=empty,
        labeled=labeled,
        **counts,
    )
