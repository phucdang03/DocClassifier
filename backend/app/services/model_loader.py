import hashlib
import re
from functools import lru_cache
from io import BytesIO
from pathlib import Path

import joblib
import numpy as np
import sklearn
from fastapi import HTTPException
from sklearn.linear_model import LogisticRegression
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.ml.training import probabilities
from app.models import DatasetVersion, ModelVersion, ModelVersionLabel


@lru_cache(maxsize=2)
def _deserialize(raw: bytes):
    # Key by the verified bytes, never a path. Shared estimators are read-only.
    return joblib.load(BytesIO(raw))


def load_verified(db: Session, model: ModelVersion):
    if (
        model.algorithm != "tfidf-logistic-ovr"
        or model.preprocessing_version != "word-tfidf-v1"
        or model.config.get("sklearn_version") != sklearn.__version__
        or db.scalar(
            select(DatasetVersion.status).where(
                DatasetVersion.id == model.dataset_version_id,
                DatasetVersion.source_verified,
                ~DatasetVersion.withdrawal_affected,
            )
        )
        != "frozen"
    ):
        raise HTTPException(
            409, "Mô hình không tương thích hoặc dataset chưa sẵn sàng hay đã bị rút quyền"
        )
    if not re.fullmatch(r"models/[0-9a-f]{32}\.joblib", model.artifact_uri):
        raise HTTPException(409, "Đường dẫn mô hình không hợp lệ")
    try:
        root = settings.storage_dir.resolve()
        path = root / Path(model.artifact_uri)
        if path.resolve(strict=True) != path or not path.is_file():
            raise HTTPException(409, "Đường dẫn mô hình không hợp lệ")
        raw = path.read_bytes()
    except (OSError, RuntimeError) as exc:
        raise HTTPException(409, "Không đọc được tệp mô hình") from exc
    # Only deserialize the exact bytes checked against the trusted training record.
    if hashlib.sha256(raw).hexdigest() != model.config.get("sha256"):
        raise HTTPException(409, "SHA-256 của mô hình không khớp")
    labels = db.scalars(
        select(ModelVersionLabel)
        .where(ModelVersionLabel.model_version_id == model.id)
        .order_by(ModelVersionLabel.class_index)
    ).all()
    try:
        bundle = _deserialize(raw) if len(raw) <= 16 * 1024**2 else joblib.load(BytesIO(raw))
        ids = [lrow.label_id for lrow in labels]
        if (
            not ids
            or bundle["label_ids"] != ids
            or bundle["sklearn_version"] != sklearn.__version__
            or bundle["threshold"] != model.config["threshold"]
            or any(
                row.class_index != i or row.threshold != bundle["threshold"]
                for i, row in enumerate(labels)
            )
            or model.config["labels"] != [dict(label_id=i, name=bundle["names"][i]) for i in ids]
            or len(bundle["estimators"]) != len(ids)
            or any(
                not isinstance(est, LogisticRegression) and est != 1.0
                for est in bundle["estimators"]
            )
        ):
            raise ValueError()
        scores = probabilities(bundle, ["kiểm tra mô hình"])
        if scores.shape != (1, len(ids)) or not np.all((scores >= 0) & (scores <= 1)):
            raise ValueError()
    except Exception as exc:
        raise HTTPException(409, "Không nạp được mô hình hoặc ánh xạ nhãn sai") from exc
    return bundle


def load_active(db: Session, label_set_id: int):
    model = db.scalar(
        select(ModelVersion).where(
            ModelVersion.label_set_id == label_set_id, ModelVersion.status == "active"
        )
    )
    if not model:
        raise HTTPException(404, "Chưa có mô hình hoạt động")
    return model, load_verified(db, model)
