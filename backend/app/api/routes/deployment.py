from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select

from app.api.deps import DbSession, require_role
from app.models import DatasetVersion, DeploymentEvent, ModelVersion, User
from app.schemas.deployment import Change, Deploy, DeploymentStatus, Event
from app.services.deployment import change, state
from app.services.model_loader import load_active, load_verified

router = APIRouter(tags=["deployment"])
base = "/label-sets/{label_set_id}/deployment"
Admin = Annotated[User, Depends(require_role("admin"))]
read = [Depends(require_role("admin"))]


@router.get(base, dependencies=read, response_model_exclude_defaults=True)
def current(label_set_id: int, db: DbSession) -> DeploymentStatus:
    info = state(db, label_set_id)
    affected = info.active_id is not None and db.scalar(
        select(DatasetVersion.withdrawal_affected)
        .join(ModelVersion, ModelVersion.dataset_version_id == DatasetVersion.id)
        .where(ModelVersion.id == info.active_id)
    )
    return DeploymentStatus(**info.model_dump(), withdrawal_affected=bool(affected))


@router.get(base + "/history", dependencies=read)
def history(
    label_set_id: int,
    db: DbSession,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
) -> list[Event]:
    state(db, label_set_id)
    return db.scalars(
        select(DeploymentEvent)
        .where(DeploymentEvent.label_set_id == label_set_id)
        .order_by(DeploymentEvent.revision.desc())
        .offset(offset)
        .limit(limit)
    ).all()


@router.post(base + "/activate")
def activate(label_set_id: int, db: DbSession, admin: Admin, data: Deploy) -> Event:
    return change(db, label_set_id, admin.id, "activate", data)


@router.post(base + "/rollback")
def rollback(label_set_id: int, db: DbSession, admin: Admin, data: Deploy) -> Event:
    return change(db, label_set_id, admin.id, "rollback", data)


@router.post(base + "/deactivate")
def deactivate(label_set_id: int, db: DbSession, admin: Admin, data: Change) -> Event:
    return change(db, label_set_id, admin.id, "deactivate", data)


@router.get(base + "/readiness", dependencies=read)
def readiness(label_set_id: int, db: DbSession):
    model, _ = load_active(db, label_set_id)
    return {"model_id": model.id, "ready": True}


@router.post("/models/{model_id}/verify", dependencies=read)
def verify(model_id: int, db: DbSession):
    model = db.get(ModelVersion, model_id)
    if model is None:
        raise HTTPException(404, "Không tìm thấy mô hình")
    load_verified(db, model)
    return {"model_id": model.id, "verified": True}
