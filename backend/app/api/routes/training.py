from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select

from app.api.deps import DbSession, require_role
from app.api.routes.datasets import get_version
from app.models import DatasetVersion, ModelVersion
from app.schemas.training import ModelOut, TrainConfig
from app.services.training import train

router = APIRouter(tags=["training"])
read = [Depends(require_role("admin"))]


@router.post(
    "/datasets/{dataset_id}/versions/{version}/train",
    dependencies=[Depends(require_role("admin"))],
    status_code=201,
)
def train_model(
    db: DbSession, config: TrainConfig, row: DatasetVersion = Depends(get_version)
) -> ModelOut:
    return train(db, row, config)


def visible_models():
    return (
        select(ModelVersion)
        .join(DatasetVersion, DatasetVersion.id == ModelVersion.dataset_version_id)
        .where(DatasetVersion.source_verified, ~DatasetVersion.withdrawal_affected)
    )


@router.get("/models", dependencies=read)
def list_models(
    db: DbSession,
    label_set_id: int | None = None,
    dataset_version_id: int | None = None,
    status: Literal["candidate", "active", "archived"] | None = None,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
) -> list[ModelOut]:
    stmt = visible_models()
    if label_set_id is not None:
        stmt = stmt.where(ModelVersion.label_set_id == label_set_id)
    if dataset_version_id is not None:
        stmt = stmt.where(ModelVersion.dataset_version_id == dataset_version_id)
    if status is not None:
        stmt = stmt.where(ModelVersion.status == status)
    return db.scalars(stmt.order_by(ModelVersion.id.desc()).offset(offset).limit(limit)).all()


@router.get("/models/{model_id}", dependencies=read)
def get_model(model_id: int, db: DbSession) -> ModelOut:
    model = db.scalar(visible_models().where(ModelVersion.id == model_id))
    if not model:
        raise HTTPException(404, "Không tìm thấy mô hình")
    return model
