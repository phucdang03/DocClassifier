from hashlib import sha256

from fastapi import HTTPException
from sqlalchemy import case, select
from sqlalchemy.orm import Session, aliased

from app.models import (
    AnnotationEvent,
    DocumentAnnotation,
    DocumentContent,
    Prediction,
    TrainingContribution,
    User,
)
from app.schemas.feedback import Feedback
from app.services import annotations
from app.services.document_labels import set_document_labels
from app.services.documents import get_accessible_document


def submit(db: Session, user: User, document_id: int, prediction_id: int, data: Feedback):
    doc = get_accessible_document(db, user, document_id, for_update=True)
    pred = db.get(Prediction, prediction_id)
    if not pred or pred.document_id != doc.id:
        raise HTTPException(404, "Không tìm thấy dự đoán")
    content = db.get(DocumentContent, doc.id)
    if (
        doc.status != "extracted"
        or not content
        or sha256(content.text.encode()).hexdigest() != pred.text_sha256
    ):
        raise HTTPException(409, "Nội dung đã thay đổi hoặc chưa sẵn sàng, cần dự đoán lại")
    sid = pred.label_set_id
    row = db.get(DocumentAnnotation, (doc.id, sid))
    annotations.check_revision(row, data.expected_revision)
    suggested = {s["label_id"] for s in pred.scores if s["selected"]}
    if data.decision == "accept":
        if pred.no_features:
            raise HTTPException(422, "Không có dự đoán để xác nhận, hãy gán nhãn bằng correct")
        wanted = suggested
    else:
        wanted = set(data.label_ids)
        if not pred.no_features and wanted == suggested:
            raise HTTPException(422, "Nhãn không thay đổi, hãy dùng accept")
    if data.confirm_empty != (not wanted):
        raise HTTPException(422, "Chỉ đặt confirm_empty=true khi đã xác nhận danh sách trống")
    set_document_labels(
        db,
        doc,
        sorted(wanted),
        user,
        sid,
        data.expected_revision,
        commit=False,
        prediction_id=None if data.share_for_training else pred.id,
        note=None if data.share_for_training else data.note,
    )
    current = db.get(DocumentAnnotation, (doc.id, sid))
    if not data.share_for_training:
        result = annotations.view(db, doc.id, sid, current, annotations.snapshot(db, doc.id, sid))
        db.commit()
        return result
    return annotations.transition(
        db,
        doc,
        sid,
        user,
        "submit",
        current.revision if current else 0,
        confirm_empty=data.confirm_empty,
        share_for_training=data.share_for_training,
        note=data.note,
        prediction_id=pred.id,
    )


def history(db: Session, user: User, document_id: int, prediction_id: int, limit: int, offset: int):
    get_accessible_document(db, user, document_id)
    pred = db.get(Prediction, prediction_id)
    if not pred or pred.document_id != document_id:
        raise HTTPException(404, "Không tìm thấy dự đoán")
    e = AnnotationEvent
    grant = TrainingContribution
    review = aliased(e)
    stmt = (
        select(e, grant, review)
        .outerjoin(
            grant,
            (grant.document_id == e.document_id)
            & (grant.label_set_id == e.label_set_id)
            & (grant.revision == e.revision),
        )
        .outerjoin(
            review,
            (review.document_id == e.document_id)
            & (review.label_set_id == e.label_set_id)
            & (
                review.revision
                == case((grant.revision.is_(None), e.revision + 1), else_=grant.decision_revision)
            )
            & (e.action == "submitted")
            & (review.action.in_(["approved", "rejected", "reopened"])),
        )
        .where(
            e.prediction_id == pred.id,
            e.document_id == document_id,
            e.label_set_id == pred.label_set_id,
        )
        .order_by(e.revision.desc())
        .offset(offset)
        .limit(limit)
    )
    suggested = {s["label_id"] for s in pred.scores if s["selected"]}
    result = []
    for event, grant, decision in db.execute(stmt):
        if event.action == "feedback_saved":
            status = "saved"
        elif grant:
            status = "withdrawn" if grant.withdrawn_at else grant.status
        else:
            status = decision.action if decision else "completed"
        ids = {s["label_id"] for s in event.labels}
        result.append(
            dict(
                prediction_id=pred.id,
                revision=event.revision,
                actor_id=event.actor_id,
                occurred_at=event.occurred_at,
                note=event.note,
                decision="correct" if pred.no_features or ids != suggested else "accept",
                label_ids=sorted(ids),
                added=sorted(ids - suggested),
                removed=sorted(suggested - ids),
                status=status,
                review_note=decision.note if decision else None,
            )
        )
    return result
