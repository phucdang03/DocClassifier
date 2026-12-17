import hashlib

import numpy as np
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.ml.training import feature_probabilities
from app.models import DocumentContent, Prediction, User
from app.schemas.prediction import Result, Score
from app.services.documents import get_accessible_document
from app.services.model_loader import load_active


def classify(db: Session, sid: int, text: str) -> Result:
    if not text.strip():
        raise HTTPException(422, "Văn bản trống")
    model, bundle = load_active(db, sid)
    features = bundle["vectorizer"].transform([text])
    scores = []
    if features.nnz:
        values = feature_probabilities(bundle, features)[0]
        if not np.all((values >= 0) & (values <= 1)):
            raise HTTPException(409, "Xác suất dự đoán không hợp lệ")
        threshold = bundle["threshold"]
        for key, value in zip(bundle["label_ids"], values, strict=True):
            scores.append(
                Score(
                    label_id=key,
                    name=bundle["names"][key],
                    probability=float(value),
                    threshold=threshold,
                    selected=bool(value >= threshold),
                )
            )
        scores.sort(key=lambda s: (-s.probability, s.label_id))
    return Result(
        label_set_id=sid,
        model_version_id=model.id,
        model_version=model.version,
        no_features=features.nnz == 0,
        scores=scores,
    )


def predict_document(db: Session, user: User, document_id: int, sid: int):
    doc = get_accessible_document(db, user, document_id, for_update=True)
    content = db.get(DocumentContent, doc.id)
    if doc.status != "extracted" or not content or not content.text.strip():
        raise HTTPException(409, "Cần tài liệu đã trích xuất có nội dung")
    result = classify(db, sid, content.text)
    row = Prediction(
        document_id=doc.id,
        actor_id=user.id,
        text_sha256=hashlib.sha256(content.text.encode()).hexdigest(),
        **result.model_dump(exclude={"predicted_label_ids"}),
    )
    db.add(row)
    db.commit()
    return row
