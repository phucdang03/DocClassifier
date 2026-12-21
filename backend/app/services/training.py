import hashlib
from uuid import uuid4

import joblib
from fastapi import HTTPException
from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.ml.training import fit
from app.models import (
    DatasetItem,
    DatasetVersion,
    Document,
    LabelSet,
    ModelVersion,
    ModelVersionLabel,
    TrainingJob,
)
from app.schemas.training import TrainConfig
from app.services.datasets import iter_samples


def ensure_active_sources(db, vid):
    if db.scalar(
        select(Document.id)
        .join(DatasetItem, DatasetItem.document_id == Document.id)
        .where(DatasetItem.dataset_version_id == vid, Document.trashed_at.is_not(None))
        .limit(1)
    ):
        raise HTTPException(409, "Phiên bản có tài liệu trong thùng rác, hãy tạo phiên bản mới")


def train(
    db: Session, version: DatasetVersion, config: TrainConfig, *, retraining: dict | None = None
):
    if version.withdrawal_affected or not version.source_verified:
        raise HTTPException(409, "Chưa xác minh nguồn dữ liệu")
    if version.status != "frozen":
        raise HTTPException(409, "Chỉ huấn luyện trên phiên bản frozen")
    sid, vid = version.label_set_id, version.id
    ensure_active_sources(db, vid)
    splits = {"train": [], "validation": [], "test": []}
    for sample in iter_samples(db, vid):
        splits[sample["split"]].append(sample)
    # A retraining snapshot and its candidate must commit together.
    if retraining is None:
        db.commit()
    try:
        bundle, metrics = fit(splits, config)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc

    uri = f"models/{uuid4().hex}.joblib"
    path = settings.storage_dir / uri
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(bundle, path, compress=3)
        with path.open("rb") as file:
            digest = hashlib.file_digest(file, "sha256").hexdigest()
        # Serialize version allocation per label set on PostgreSQL.
        db.scalar(select(LabelSet.id).where(LabelSet.id == sid).with_for_update())
        # Normal training releases its read transaction while fitting. Re-check on publish.
        if db.scalar(select(DatasetVersion.withdrawal_affected).where(DatasetVersion.id == vid)):
            raise HTTPException(409, "Đã rút quyền trong khi huấn luyện")
        ensure_active_sources(db, vid)
        last = db.scalar(
            select(func.max(ModelVersion.version)).where(ModelVersion.label_set_id == sid)
        )
        model = ModelVersion(
            label_set_id=sid,
            dataset_version_id=vid,
            version=(last or 0) + 1,
            algorithm="tfidf-logistic-ovr",
            preprocessing_version="word-tfidf-v1",
            artifact_uri=uri,
            config={
                **config.model_dump(),
                **({"retraining": retraining} if retraining is not None else {}),
                "sklearn_version": bundle["sklearn_version"],
                "sha256": digest,
                "labels": [dict(label_id=i, name=bundle["names"][i]) for i in bundle["label_ids"]],
            },
            metrics=metrics,
        )
        db.add(model)
        db.flush()
        db.add_all(
            [
                ModelVersionLabel(
                    model_version_id=model.id,
                    label_set_id=sid,
                    label_id=key,
                    class_index=index,
                    threshold=config.threshold,
                )
                for index, key in enumerate(bundle["label_ids"])
            ]
        )
        if lease := db.info.get("training_lease"):
            number, token = lease
            result = db.execute(
                update(TrainingJob)
                .where(
                    TrainingJob.id == number,
                    TrainingJob.token == token,
                    TrainingJob.state == "running",
                )
                .values(state="done", model_id=model.id, token=None)
            )
            if result.rowcount != 1:
                raise HTTPException(409, "Tác vụ đã được nhận lại")
        db.commit()
        return model
    except Exception as exc:
        db.rollback()
        path.unlink(missing_ok=True)
        if isinstance(exc, IntegrityError):
            raise HTTPException(409, "Không lưu được phiên bản, hãy kiểm tra lại dữ liệu") from exc
        if isinstance(exc, OSError):
            raise HTTPException(500, "Không ghi được tệp mô hình") from exc
        raise
