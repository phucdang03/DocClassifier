from collections import defaultdict
from hashlib import sha256

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session, aliased

from app.models import (
    AnnotationEvent,
    Dataset,
    DatasetItem,
    DatasetItemLabel,
    DatasetVersion,
    Document,
    DocumentContent,
    Prediction,
    TrainingContribution,
)
from app.schemas.dataset import Build, Split
from app.services.contributions import lock_set


def assign_splits(texts, config: Build):
    # Keep identical content together even across different owners/file formats.
    groups = defaultdict(list)
    for doc_id, text in texts:
        key = sha256(" ".join(text.split()).encode()).digest()
        groups[key].append(doc_id)
    ordered = sorted(groups, key=lambda k: sha256(str(config.seed).encode() + k).digest())
    n = len(ordered)
    sizes = [n * p // 100 for p in (config.validation_percent, config.test_percent)]
    if n >= 1 + bool(config.validation_percent) + bool(config.test_percent):
        sizes = [
            max(size, int(p > 0))
            for size, p in zip(sizes, (config.validation_percent, config.test_percent))
        ]
        if sum(sizes) >= n:
            sizes[sizes.index(max(sizes))] -= 1
    validation, test = sizes
    return {
        doc_id: "validation" if i < validation else "test" if i < validation + test else "train"
        for i, key in enumerate(ordered)
        for doc_id in groups[key]
    }


def inherited_splits(db: Session, parent_id: int, rows):
    # Keep existing documents and copies of their text in the original split.
    by_doc = {}
    by_text = {}

    def key(text):
        return sha256(" ".join(text.split()).encode()).digest()

    stmt = select(DatasetItem.document_id, DatasetItem.text_snapshot, DatasetItem.split).where(
        DatasetItem.dataset_version_id == parent_id
    )
    for doc_id, text, split in db.execute(stmt):
        by_doc[doc_id] = split
        by_text[key(text)] = split
    for row in rows:
        if row.id in by_doc:
            group = key(row.text)
            if by_text.setdefault(group, by_doc[row.id]) != by_doc[row.id]:
                raise HTTPException(409, "Nội dung mới trùng với tập khác, cần chia lại dataset")
    return {row.id: by_text.get(key(row.text), "train") for row in rows}


def build_version(
    db: Session,
    dataset: Dataset,
    config: Build,
    *,
    parent_id: int | None = None,
    feedback_ids: list[int] | None = None,
):
    sid = dataset.label_set_id
    lock_set(db, sid)
    if parent_id is not None and not db.scalar(
        select(DatasetVersion.id).where(
            DatasetVersion.id == parent_id,
            DatasetVersion.source_verified,
            ~DatasetVersion.withdrawal_affected,
        )
    ):
        raise HTTPException(409, "Nguồn huấn luyện đã bị rút quyền")
    # Join the independent decision to the exact submitted event, never live labels.
    a, e = TrainingContribution, AnnotationEvent
    submitted = aliased(AnnotationEvent)
    stmt = (
        select(
            Document.id,
            DocumentContent.text,
            submitted.revision,
            submitted.labels,
            submitted.confirmed_empty,
            submitted.prediction_id,
            submitted.shared_text_sha256,
            Prediction.text_sha256,
        )
        .select_from(Document)
        .join(DocumentContent, DocumentContent.document_id == Document.id)
        .join(a, a.document_id == Document.id)
        .join(
            e,
            (e.document_id == a.document_id)
            & (e.label_set_id == a.label_set_id)
            & (e.revision == a.decision_revision),
        )
        .join(
            submitted,
            (submitted.document_id == a.document_id)
            & (submitted.label_set_id == a.label_set_id)
            & (submitted.revision == a.revision),
        )
        .outerjoin(Prediction, Prediction.id == submitted.prediction_id)
        .where(
            Document.trashed_at.is_(None),
            Document.status == "extracted",
            a.label_set_id == sid,
            a.status == "approved",
            a.withdrawn_at.is_(None),
            e.status == "approved",
            e.action == "approved",
            submitted.status == "completed",
            submitted.action == "submitted",
            submitted.actor_id == Document.owner_id,
            submitted.shared_text_sha256.is_not(None),
        )
        .order_by(Document.id)
        .with_for_update(of=Document, read=True)
    )
    rows = [
        r
        for r in db.execute(stmt)
        if r.shared_text_sha256 == sha256(r.text.encode()).hexdigest()
        and (r.prediction_id is None or r.text_sha256 == r.shared_text_sha256)
        and r.text.strip()
        and (r.labels or (config.include_empty and r.confirmed_empty))
    ]
    if not rows:
        raise HTTPException(409, "Không có tài liệu đủ điều kiện")
    if parent_id is None:
        splits = assign_splits(((r.id, r.text) for r in rows), config)
    else:
        splits = inherited_splits(db, parent_id, rows)
        eligible = [
            r.prediction_id for r in rows if r.prediction_id is not None and splits[r.id] == "train"
        ]
        if not eligible:
            raise HTTPException(409, "Chưa có phản hồi đã duyệt đủ điều kiện trong train")
        if feedback_ids is not None:
            feedback_ids.extend(eligible)
    last = db.scalar(
        select(func.max(DatasetVersion.version)).where(DatasetVersion.dataset_id == dataset.id)
    )
    version = DatasetVersion(
        source_verified=True, dataset_id=dataset.id, label_set_id=sid, version=(last or 0) + 1
    )
    db.add(version)
    db.flush()
    for start in range(0, len(rows), 500):
        batch = rows[start : start + 500]
        items = [
            DatasetItem(
                dataset_version_id=version.id,
                label_set_id=sid,
                document_id=r.id,
                submission_revision=r.revision,
                text_snapshot=r.text,
                split=splits[r.id],
            )
            for r in batch
        ]
        db.add_all(items)
        db.flush()
        db.add_all(
            [
                DatasetItemLabel(
                    item_id=item.id,
                    label_set_id=sid,
                    label_id=label["label_id"],
                    name_snapshot=label["name"],
                )
                for item, r in zip(items, batch)
                for label in r.labels
            ]
        )
        db.flush()
    return version


def samples(db: Session, version_id: int, split: Split | None, offset: int, limit: int):
    items = _items(version_id, split).offset(offset).limit(limit)
    return _with_labels(db, db.scalars(items).all())


def _items(version_id, split):
    stmt = select(DatasetItem).where(DatasetItem.dataset_version_id == version_id)
    if split:
        stmt = stmt.where(DatasetItem.split == split)
    return stmt.order_by(DatasetItem.id)


def iter_samples(db: Session, version_id: int, split: Split | None = None, batch_size: int = 500):
    """Scan a frozen version without repeatedly skipping earlier rows."""
    stmt = _items(version_id, split)
    cursor = 0
    while items := db.scalars(stmt.where(DatasetItem.id > cursor).limit(batch_size)).all():
        yield from _with_labels(db, items)
        cursor = items[-1].id
        if len(items) < batch_size:
            break


def _with_labels(db, items):
    if not items:
        return []
    labels = defaultdict(list)
    for label in db.scalars(
        select(DatasetItemLabel)
        .where(DatasetItemLabel.item_id.in_([i.id for i in items]))
        .order_by(DatasetItemLabel.label_id)
    ):
        labels[label.item_id].append(dict(label_id=label.label_id, name=label.name_snapshot))
    return [
        dict(document_id=i.document_id, text=i.text_snapshot, split=i.split, labels=labels[i.id])
        for i in items
    ]
