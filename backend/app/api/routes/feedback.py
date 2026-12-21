from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.api.deps import CurrentUser, DbSession, require_role
from app.models import Dataset, DatasetVersion, ModelVersion
from app.schemas.annotation import AnnotationOut
from app.schemas.dataset import Build
from app.schemas.feedback import Feedback, Retrain
from app.schemas.training import ModelOut, TrainConfig
from app.services import feedback
from app.services.datasets import build_version
from app.services.training import train

router = APIRouter(tags=["feedback"])
base = "/documents/{document_id}/predictions/{prediction_id}/feedback"


@router.post(base)
def submit(
    document_id: int, prediction_id: int, data: Feedback, db: DbSession, user: CurrentUser
) -> AnnotationOut:
    return feedback.submit(db, user, document_id, prediction_id, data)


@router.get(base)
def history(
    document_id: int,
    prediction_id: int,
    db: DbSession,
    user: CurrentUser,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
):
    return feedback.history(db, user, document_id, prediction_id, limit, offset)


@router.post(
    "/models/{model_id}/retrain", dependencies=[Depends(require_role("admin"))], status_code=201
)
def retrain(model_id: int, data: Retrain, db: DbSession) -> ModelOut:
    parent = db.get(ModelVersion, model_id)
    if not parent:
        raise HTTPException(404, "Không tìm thấy mô hình")
    source = db.get(DatasetVersion, parent.dataset_version_id)
    if not source or not source.source_verified or source.withdrawal_affected:
        raise HTTPException(404, "Không tìm thấy mô hình")
    if source.status != "frozen" or parent.algorithm != "tfidf-logistic-ovr":
        raise HTTPException(409, "Mô hình nguồn không phù hợp")
    config = data.training or TrainConfig(**{k: parent.config[k] for k in TrainConfig.model_fields})
    dataset = db.scalar(select(Dataset).where(Dataset.id == source.dataset_id).with_for_update())
    ids = []
    try:
        version = build_version(
            db,
            dataset,
            Build(include_empty=data.include_empty),
            parent_id=source.id,
            feedback_ids=ids,
        )
        version.status = "frozen"
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(409, "Không tạo được phiên bản dataset mới") from exc
    return train(
        db,
        version,
        config,
        retraining=dict(
            parent_model_id=parent.id,
            dataset_id=dataset.id,
            dataset_version=version.version,
            feedback_count=len(ids),
            include_empty=data.include_empty,
        ),
    )
