"""Offline comparison for a quiescent snapshot. Never deserialize restored artifacts."""

import hashlib
import json
import re

from sqlalchemy import select

from app.core.config import settings
from app.core.database import Base
from app.models import DatasetItem, DatasetVersion, Document, ModelVersion, TrainingContribution
from app.services import originals


def inventory(db, store):
    tables = {}
    for name, table in sorted(Base.metadata.tables.items()):
        rows = sorted(
            json.dumps(list(row), sort_keys=True, default=str) for row in db.execute(select(table))
        )
        tables[name] = [len(rows), hashlib.sha256(json.dumps(rows).encode()).hexdigest()]
    for doc in db.scalars(select(Document)):
        if doc.purge_pending:
            raise ValueError("Pending purge")
        originals.verify(store.read(doc.storage_path), doc.content_hash)
    for model in db.scalars(select(ModelVersion)):
        path = settings.storage_dir.resolve() / model.artifact_uri
        if (
            not re.fullmatch(r"models/[0-9a-f]{32}\.joblib", model.artifact_uri)
            or path.resolve() != path
        ):
            raise ValueError("Invalid artifact")
        originals.verify(path.read_bytes(), model.config.get("sha256"))
    return tables


def compare(db, store, expected):
    if inventory(db, store) != expected:
        raise ValueError("Snapshot mismatch")


def withdrawals(db):
    c = TrainingContribution
    return set(
        db.execute(
            select(c.document_id, c.label_set_id, c.revision).where(c.withdrawn_at.is_not(None))
        ).tuples()
    )


def verify_revocations(db, latest):
    if not latest <= withdrawals(db):
        raise ValueError("Missing withdrawals")
    for doc, sid, rev in latest:
        item = DatasetItem
        unsafe = db.scalar(
            select(item.id)
            .join(DatasetVersion, DatasetVersion.id == item.dataset_version_id)
            .where(
                item.document_id == doc,
                item.label_set_id == sid,
                (item.submission_revision == rev) | item.submission_revision.is_(None),
                DatasetVersion.withdrawal_affected.is_(False),
            )
        )
        if unsafe is not None:
            raise ValueError("Unrestricted dataset")
