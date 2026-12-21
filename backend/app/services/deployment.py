from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import DeploymentEvent, LabelSet, ModelVersion
from app.schemas.deployment import Change, Deploy, State
from app.services.model_loader import load_verified


def state(db: Session, sid: int, *, lock=False):
    stmt = select(LabelSet.id).where(LabelSet.id == sid, LabelSet.owner_id.is_(None))
    if db.scalar(stmt.with_for_update() if lock else stmt) is None:
        raise HTTPException(404, "Không tìm thấy bộ nhãn")
    revision = (
        select(func.max(DeploymentEvent.revision))
        .where(DeploymentEvent.label_set_id == sid)
        .scalar_subquery()
    )
    active = (
        select(ModelVersion.id)
        .where(ModelVersion.label_set_id == sid, ModelVersion.status == "active")
        .scalar_subquery()
    )
    rev, mid = db.execute(select(revision, active)).one()
    return State(label_set_id=sid, revision=rev or 0, active_id=mid)


def change(db: Session, sid: int, actor_id: int, action: str, data: Change):
    current = state(db, sid, lock=True)
    if data.expected_revision != current.revision:
        raise HTTPException(409, "Trạng thái đã thay đổi, hãy đọc lại revision")
    target = None
    if isinstance(data, Deploy):
        target = db.scalar(
            select(ModelVersion).where(
                ModelVersion.id == data.model_id, ModelVersion.label_set_id == sid
            )
        )
        if target is None:
            raise HTTPException(404, "Không tìm thấy mô hình trong bộ nhãn")
        expected = "candidate" if action == "activate" else "archived"
        if target.status != expected:
            raise HTTPException(409, f"Chỉ áp dụng cho mô hình {expected}")
        load_verified(db, target)
    elif current.active_id is None:
        raise HTTPException(409, "Chưa có mô hình hoạt động")
    event = DeploymentEvent(
        label_set_id=sid,
        revision=current.revision + 1,
        actor_id=actor_id,
        action=action,
        note=data.note,
        previous_id=current.active_id,
        active_id=target.id if target else None,
    )
    try:
        if current.active_id is not None:
            db.get(ModelVersion, current.active_id).status = "archived"
            db.flush()  # Release the partial unique index before activating the replacement.
        if target:
            target.status = "active"
        db.add(event)
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(409, "Không thể chuyển phiên bản, hãy đọc lại trạng thái") from exc
    return event
