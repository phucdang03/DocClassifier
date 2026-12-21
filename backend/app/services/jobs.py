"""Training jobs survive process restarts. Only the current lease may publish."""

import hashlib
import json
import time
import uuid

from fastapi import HTTPException
from sqlalchemy import or_, select, update
from sqlalchemy.exc import IntegrityError

from app.core.config import settings
from app.models import (
    DatasetVersion,
    Document,
    ModelVersion,
    TrainingContribution,
    TrainingJob,
    User,
)
from app.schemas.feedback import Retrain
from app.schemas.training import TrainConfig
from app.services.training import train


def public(job):
    return dict(
        id=job.id, state=job.state, attempts=job.attempts, error=job.error, model_id=job.model_id
    )


def fingerprint(db, kind, source_id, config):
    digest = hashlib.sha256(json.dumps([kind, source_id, config], sort_keys=True).encode())
    if kind == "retrain":
        model = db.get(ModelVersion, source_id)
        if model is None:
            raise HTTPException(404, "Không tìm thấy mô hình")
        c = TrainingContribution
        rows = (
            select(c.document_id, c.revision)
            .join(Document, Document.id == c.document_id)
            .where(
                c.label_set_id == model.label_set_id,
                c.status == "approved",
                c.withdrawn_at.is_(None),
                Document.trashed_at.is_(None),
            )
            .order_by(c.document_id, c.revision)
        )
        for doc, revision in db.execute(rows):
            digest.update(f"/{doc}-{revision}".encode())
    return digest.hexdigest()


def enqueue(db, user, kind, source_id, body):
    config = body.model_dump()
    key = fingerprint(db, kind, source_id, config)
    job = TrainingJob(key=key, owner_id=user.id, kind=kind, source_id=source_id, config=config)
    db.add(job)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        job = db.scalar(select(TrainingJob).where(TrainingJob.key == key))
        if not job:
            raise
        if job.state == "failed":
            db.execute(
                update(TrainingJob)
                .where(TrainingJob.id == job.id, TrainingJob.state == "failed")
                .values(state="queued", attempts=0, owner_id=user.id, error=None, started=None)
            )
            db.commit()
            db.refresh(job)
    return public(job)


def reserve(db):
    j = TrainingJob
    stale = int(time.time()) - settings.extraction_timeout_seconds
    ready = or_(j.state == "queued", (j.state == "running") & (j.started <= stale))
    job = db.scalar(
        select(j).where(ready).order_by(j.attempts, j.id).limit(1).with_for_update(skip_locked=True)
    )
    if not job:
        return None
    if job.attempts >= 3:
        job.state = "failed"
        job.error = "Đã hết 3 lượt tự động"
        job.token = None
        db.commit()
        return None
    token = uuid.uuid4().hex
    result = db.execute(
        update(j)
        .where(j.id == job.id, ready, j.attempts == job.attempts)
        .values(
            token=token,
            state="running",
            started=int(time.time()),
            attempts=j.attempts + 1,
            error=None,
        )
        .returning(j.id)
        .execution_options(synchronize_session=False)
    )
    number = result.scalar()
    db.commit()
    return (number, token) if number else None


def execute(factory, number, token):
    from app.api.routes.feedback import retrain

    with factory() as db:
        j = TrainingJob
        current = (j.id == number, j.token == token, j.state == "running")
        job = db.scalar(select(j).where(*current))
        if not job:
            return
        try:
            actor = db.get(User, job.owner_id)
            if not actor or actor.locked or actor.role != "admin":
                raise HTTPException(403, "Tài khoản không còn quyền huấn luyện")
            db.info["training_lease"] = (number, token)
            if job.kind == "retrain":
                if fingerprint(db, job.kind, job.source_id, job.config) != job.key:
                    raise HTTPException(409, "Nguồn đã thay đổi, cần gửi lại")
                retrain(job.source_id, Retrain(**job.config), db)
            else:
                version = db.get(DatasetVersion, job.source_id)
                if not version:
                    raise HTTPException(409, "Không còn phiên bản dữ liệu")
                train(db, version, TrainConfig(**job.config))
        except Exception as exc:
            db.rollback()
            permanent = isinstance(exc, HTTPException) and exc.status_code < 500
            msg = str(exc.detail) if permanent else "Không hoàn tất huấn luyện"
            from sqlalchemy import case

            db.execute(
                update(j)
                .where(*current)
                .values(
                    token=None,
                    error=msg[:500],
                    state="failed"
                    if permanent
                    else case((j.attempts < 3, "queued"), else_="failed"),
                )
            )
            db.commit()


def run_training(factory):
    with factory() as db:
        lease = reserve(db)
    if lease:
        execute(factory, *lease)
    return bool(lease)
