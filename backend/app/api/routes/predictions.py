from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import select

from app.api.deps import CurrentUser, DbSession
from app.models import Prediction
from app.schemas.prediction import PredictionOut, Preview, RequestPrediction, Result
from app.services.documents import get_accessible_document
from app.services.predictions import classify, predict_document

router = APIRouter(tags=["classification"])
base = "/documents/{document_id}/predictions"


@router.post("/predictions/preview")
def preview(data: Preview, db: DbSession, user: CurrentUser) -> Result:
    return classify(db, data.label_set_id, data.text)


@router.post(base, status_code=201)
def predict(
    document_id: int, data: RequestPrediction, db: DbSession, user: CurrentUser
) -> PredictionOut:
    return predict_document(db, user, document_id, data.label_set_id)


@router.get(base)
def history(
    document_id: int,
    db: DbSession,
    user: CurrentUser,
    label_set_id: int | None = Query(None, gt=0),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
) -> list[PredictionOut]:
    get_accessible_document(db, user, document_id)
    stmt = select(Prediction).where(Prediction.document_id == document_id)
    if label_set_id is not None:
        stmt = stmt.where(Prediction.label_set_id == label_set_id)
    return db.scalars(stmt.order_by(Prediction.id.desc()).offset(offset).limit(limit)).all()


@router.get(base + "/{prediction_id}")
def detail(document_id: int, prediction_id: int, db: DbSession, user: CurrentUser) -> PredictionOut:
    get_accessible_document(db, user, document_id)
    row = db.scalar(
        select(Prediction).where(
            Prediction.document_id == document_id, Prediction.id == prediction_id
        )
    )
    if not row:
        raise HTTPException(404, "Không tìm thấy dự đoán")
    return row
