"""Permission to use a specific submission, independent of subsequent personal edits."""

from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models import AnnotationEvent, DatasetItem, DatasetVersion, LabelSet, TrainingContribution

ACTIVE = ("completed", "approved")


def scope(doc_id: int, sid: int):
    c = TrainingContribution
    return (c.document_id == doc_id, c.label_set_id == sid, c.withdrawn_at.is_(None))


def active(db: Session, doc_id: int, sid: int):
    c = TrainingContribution
    return db.scalar(select(c).where(*scope(doc_id, sid), c.status.in_(ACTIVE)))


def pending(db: Session, doc_id: int, sid: int):
    grant = active(db, doc_id, sid)
    if not grant or grant.status != "completed":
        raise HTTPException(404, "Không tìm thấy bản gửi duyệt")
    return grant


def owner_state(db: Session, doc_id: int, sid: int):
    c = TrainingContribution
    grant = active(db, doc_id, sid)
    if grant:
        event = db.get(AnnotationEvent, (doc_id, sid, grant.revision))
        return dict(
            can_withdraw=True,
            contribution=dict(
                revision=grant.revision,
                status=grant.status,
                labels=[label["name"] for label in event.labels],
            ),
        )
    # A reopened submission may still be present in a frozen 0012 snapshot.
    previous = db.scalar(
        select(c.revision).where(*scope(doc_id, sid), c.status == "reopened").limit(1)
    )
    return dict(can_withdraw=previous is not None)


def lock_set(db: Session, sid: int):
    """Serialize snapshot creation and withdrawal. Lock before reading contributions."""
    db.scalar(select(LabelSet.id).where(LabelSet.id == sid).with_for_update(key_share=True))


def withdraw(db: Session, doc_id: int, sid: int):
    """Revoke all grants for this document/set. 0012 snapshots only know this pair."""
    c = TrainingContribution
    result = db.execute(
        update(c)
        .where(*scope(doc_id, sid), c.status != "rejected")
        .values(withdrawn_at=datetime.now(timezone.utc))
    )
    if not result.rowcount:
        raise HTTPException(409, "Không còn quyền huấn luyện để rút")
    versions = select(DatasetItem.dataset_version_id).where(
        DatasetItem.document_id == doc_id, DatasetItem.label_set_id == sid
    )
    db.execute(
        update(DatasetVersion)
        .where(DatasetVersion.id.in_(versions))
        .values(withdrawal_affected=True)
    )
