import json

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError

from app.api.deps import DbSession, require_role
from app.models import Dataset, DatasetItem, DatasetItemLabel, DatasetVersion, LabelSet
from app.schemas.dataset import Build, DatasetCreate, DatasetOut, Split, VersionOut
from app.services.datasets import build_version, iter_samples, samples

admin = [Depends(require_role("admin"))]
router = APIRouter(
    prefix="/datasets", tags=["datasets"], dependencies=[Depends(require_role("admin"))]
)
versions = "/{dataset_id}/versions"
detail = versions + "/{version}"


def get_version(db: DbSession, dataset_id: int, version: int):
    stmt = select(DatasetVersion).where(
        DatasetVersion.source_verified,
        DatasetVersion.dataset_id == dataset_id,
        DatasetVersion.version == version,
    )
    row = db.scalar(stmt)
    if not row:
        raise HTTPException(404, "Không tìm thấy phiên bản")
    if row.withdrawal_affected:
        raise HTTPException(409, "Phiên bản bị cách ly vì chủ kho đã rút quyền huấn luyện")
    return row


def editable(db: DbSession, dataset_id: int, version: int):
    db.scalar(select(Dataset).where(Dataset.id == dataset_id).with_for_update())
    row = get_version(db, dataset_id, version)
    if row.status != "draft":
        raise HTTPException(409, "Phiên bản đã đóng băng")
    return row


@router.post("", dependencies=admin, status_code=201)
def create_dataset(db: DbSession, data: DatasetCreate) -> DatasetOut:
    if not db.scalar(
        select(LabelSet.id).where(LabelSet.id == data.label_set_id, LabelSet.owner_id.is_(None))
    ):
        raise HTTPException(404, "Không tìm thấy bộ nhãn")
    row = Dataset(**data.model_dump())
    db.add(row)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Tên dataset đã tồn tại trong bộ nhãn")
    return row


@router.get("")
def list_datasets(
    db: DbSession,
    label_set_id: int | None = None,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
) -> list[DatasetOut]:
    stmt = select(Dataset)
    if label_set_id is not None:
        stmt = stmt.where(Dataset.label_set_id == label_set_id)
    return db.scalars(stmt.order_by(Dataset.id).offset(offset).limit(limit)).all()


@router.post(versions, dependencies=admin, status_code=201)
def create_version(dataset_id: int, db: DbSession, data: Build) -> VersionOut:
    dataset = db.scalar(select(Dataset).where(Dataset.id == dataset_id).with_for_update())
    if not dataset:
        raise HTTPException(404, "Không tìm thấy dataset")
    try:
        row = build_version(db, dataset, data)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Dữ liệu nguồn hoặc phiên bản đã thay đổi")
    return row


@router.get(versions)
def list_versions(
    dataset_id: int,
    db: DbSession,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
) -> list[VersionOut]:
    if not db.get(Dataset, dataset_id):
        raise HTTPException(404, "Không tìm thấy dataset")
    return db.scalars(
        select(DatasetVersion)
        .where(DatasetVersion.source_verified, DatasetVersion.dataset_id == dataset_id)
        .order_by(DatasetVersion.version.desc())
        .offset(offset)
        .limit(limit)
    ).all()


@router.get(detail)
def stats(db: DbSession, row: DatasetVersion = Depends(get_version)):
    item, link = DatasetItem, DatasetItemLabel
    scope = item.dataset_version_id == row.id
    splits = dict(train=0, validation=0, test=0)
    splits.update(
        db.execute(select(item.split, func.count()).where(scope).group_by(item.split)).all()
    )
    labels = (
        db.execute(
            select(link.label_id, link.name_snapshot.label("name"), func.count().label("count"))
            .join(item, item.id == link.item_id)
            .where(scope)
            .group_by(link.label_id, link.name_snapshot)
            .order_by(link.label_id)
        )
        .mappings()
        .all()
    )
    empty = db.scalar(
        select(func.count())
        .select_from(item)
        .where(scope, ~select(link.item_id).where(link.item_id == item.id).exists())
    )
    return dict(
        version=VersionOut.model_validate(row, from_attributes=True),
        total=sum(splits.values()),
        splits=splits,
        empty=empty,
        labels=labels,
    )


@router.get(detail + "/items")
def items(
    db: DbSession,
    row: DatasetVersion = Depends(get_version),
    split: Split | None = None,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
):
    return samples(db, row.id, split, offset, limit)


@router.post(detail + "/freeze", dependencies=admin)
def freeze(db: DbSession, row: DatasetVersion = Depends(editable)) -> VersionOut:
    if not db.scalar(
        select(DatasetItem.id)
        .where(DatasetItem.dataset_version_id == row.id, DatasetItem.split == "train")
        .limit(1)
    ):
        raise HTTPException(409, "Thiếu mẫu train")
    row.status = "frozen"
    db.commit()
    return row


@router.delete(detail, dependencies=admin, status_code=204)
def discard(db: DbSession, row: DatasetVersion = Depends(editable)):
    scope = DatasetItem.dataset_version_id == row.id
    db.execute(
        delete(DatasetItemLabel).where(
            DatasetItemLabel.item_id.in_(select(DatasetItem.id).where(scope))
        )
    )
    db.execute(delete(DatasetItem).where(scope))
    db.delete(row)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Phiên bản đang được sử dụng")


@router.get(detail + "/export", response_class=StreamingResponse)
def export(db: DbSession, row: DatasetVersion = Depends(get_version), split: Split | None = None):
    if row.status != "frozen":
        raise HTTPException(409, "Cần đóng băng trước khi xuất")

    def lines():
        for sample in iter_samples(db, row.id, split, batch_size=100):
            yield json.dumps(sample, ensure_ascii=False) + "\n"

    return StreamingResponse(
        lines(),
        media_type="application/x-ndjson",
        headers={
            "Content-Disposition": f'attachment; filename="dataset-{row.dataset_id}-v{row.version}.jsonl"'
        },
    )
