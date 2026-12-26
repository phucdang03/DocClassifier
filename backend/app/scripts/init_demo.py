"""Bootstrap only the fixed, synthetic Sprint 09.4 corpus in a dedicated namespace."""

import argparse
import hashlib
import json
from collections import Counter
from contextlib import ExitStack
from pathlib import Path
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import engine
from app.models import (
    Dataset,
    DatasetItem,
    DatasetItemLabel,
    DatasetVersion,
    Document,
    DocumentContent,
    Label,
    LabelSet,
    User,
)
from app.schemas.deployment import Deploy
from app.schemas.training import TrainConfig
from app.services.deployment import change
from app.services.model_loader import load_active
from app.services.predictions import classify
from app.services.training import train

NAME = "DEMO · Tiếng Việt 10.4"
NOTICE = "Dữ liệu tự soạn, chưa duyệt nghiệp vụ. Không dùng để ra quyết định thật."
DIGEST = "5927f103154e1de315b5330894ff482788734b2dc69c876bbbed596082e5524a"
LABELS = ["Công nghệ", "Nhân sự", "Pháp lý", "Tài chính"]


def read_fixture(path):
    raw = path.read_text(encoding="utf-8")
    if hashlib.sha256(raw.encode()).hexdigest() != DIGEST:
        raise ValueError("Expected the unmodified Sprint 09.4 fixture")
    rows = [json.loads(line) for line in raw.splitlines()]
    keys = {" ".join(row["text"].casefold().split()) for row in rows}
    counts = Counter(row["split"] for row in rows)
    if len(keys) != 80 or "" in keys or counts != dict(train=40, validation=20, test=20):
        raise ValueError("Invalid split or overlapping samples")
    return rows


def snapshot(db, sid, rows, cleanup):
    # A disabled technical owner, never an administrator or a simulated reviewer.
    owner = User(email="vi104@demo.invalid", password_hash="!", role="user")
    labels = {name: Label(label_set_id=sid, name=name) for name in LABELS}
    dataset = Dataset(name="DEMO · vi94 · 80 câu", label_set_id=sid)
    db.add_all([owner, dataset, *labels.values()])
    db.flush()
    version = DatasetVersion(
        source_verified=True, label_set_id=sid, dataset_id=dataset.id, version=1
    )
    db.add(version)
    db.flush()
    for index, row in enumerate(rows, 1):
        data = row["text"].encode()
        relative = f"uploads/{uuid4().hex}.txt"
        path = settings.storage_dir / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as f:
            cleanup.callback(path.unlink, missing_ok=True)
            f.write(data)
        doc = Document(
            owner_id=owner.id,
            filename=f"DEMO-vi94-{index:02}.txt",
            file_type="txt",
            file_size=len(data),
            content_hash=hashlib.sha256(data).hexdigest(),
            storage_path=relative,
            status="extracted",
        )
        db.add(doc)
        db.flush()
        db.add(
            DocumentContent(
                document_id=doc.id,
                text=row["text"],
                meta={"demo": True, "source": "vi94.jsonl", "sha256": DIGEST},
            )
        )
        item = DatasetItem(
            label_set_id=sid,
            dataset_version_id=version.id,
            document_id=doc.id,
            text_snapshot=row["text"],
            split=row["split"],
        )
        db.add(item)
        db.flush()
        for name in row["labels"]:
            db.add(
                DatasetItemLabel(
                    item_id=item.id, label_set_id=sid, label_id=labels[name].id, name_snapshot=name
                )
            )
    db.flush()
    version.status = "frozen"
    db.flush()
    return version


def initialize(bind, path):
    if settings.original_store != "disk":
        raise RuntimeError("Import on a disk copy before migration")
    rows = read_fixture(path)
    # Contain service-level commits within a single outer transaction.
    with ExitStack() as cleanup:
        with (
            bind.begin() as conn,
            Session(bind=conn, expire_on_commit=False, join_transaction_mode="rollback_only") as db,
        ):
            group = db.scalar(
                select(LabelSet).where(LabelSet.name == NAME, LabelSet.owner_id.is_(None))
            )
            created = group is None
            if created:
                group = LabelSet(name=NAME, description=NOTICE)
                db.add(group)
                db.flush()
                version = snapshot(db, group.id, rows, cleanup)
                model = train(db, version, TrainConfig())
                cleanup.callback(
                    (settings.storage_dir / model.artifact_uri).unlink, missing_ok=True
                )
                metrics = model.metrics
                if (
                    metrics["constant_label_ids"]
                    or metrics["unconverged_label_ids"]
                    or metrics["validation"]["f1_micro"] < 0.70
                ):
                    raise ValueError("DEMO failed validation")
                change(
                    db,
                    group.id,
                    None,
                    "activate",
                    Deploy(
                        expected_revision=0,
                        model_id=model.id,
                        note=f"CLI DEMO vi94 {DIGEST}. {NOTICE}",
                    ),
                )
            # Do not reactivate, retrain or replace an existing deployment.
            active, _ = load_active(db, group.id)
            probe = classify(db, group.id, "Sao lưu cơ sở dữ liệu trên máy chủ")
            if len(probe.scores) != 4 or not any(s.selected for s in probe.scores):
                raise ValueError("DEMO failed prediction check")
            result = dict(
                created=created,
                label_set_id=group.id,
                model_id=active.id,
                dataset_version_id=active.dataset_version_id,
                metrics=active.metrics,
                probe=[s.name for s in probe.scores if s.selected],
            )
        cleanup.pop_all()
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=NOTICE)
    parser.add_argument("fixture", type=Path)
    parser.add_argument("--activate-demo", action="store_true", required=True)
    args = parser.parse_args()
    print(json.dumps(initialize(engine, args.fixture), ensure_ascii=False))
