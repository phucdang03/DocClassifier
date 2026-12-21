from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import and_, func, select
from sqlalchemy.exc import IntegrityError, OperationalError

from app.api.deps import CurrentUser, DbSession, require_role
from app.models.document import Document
from app.models.document_label import DocumentLabel
from app.models.label import Label
from app.schemas.label import LabelCreate, LabelOut, LabelStat, LabelStats, LabelUpdate
from app.services import annotations
from app.services.taxonomy import accessible_ids, ensure_unique, require_set

router = APIRouter(prefix="/labels", tags=["labels"])


ManageLabels = Depends(require_role("admin"))


def _get_or_404(db: DbSession, label_id: int, user) -> Label:
    label = db.scalar(
        select(Label).where(Label.id == label_id, Label.label_set_id.in_(accessible_ids(user)))
    )
    if label is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy label")
    return label


def _ensure_name_free(
    db: DbSession, name: str, exclude_id: int | None = None, label_set_id: int = 1
) -> None:
    query = select(Label.name).where(Label.label_set_id == label_set_id)
    if exclude_id is not None:
        query = query.where(Label.id != exclude_id)
    ensure_unique(db, query, name)


@router.get("", response_model=list[LabelOut])
def list_labels(
    db: DbSession, user: CurrentUser, active_only: bool = False, label_set_id: int | None = None
):
    query = select(Label).where(Label.label_set_id.in_(accessible_ids(user))).order_by(Label.name)
    if label_set_id is not None:
        require_set(db, label_set_id, user)
        query = query.where(Label.label_set_id == label_set_id)
    if active_only:
        query = query.where(Label.is_active)
    return db.scalars(query).all()


@router.get("/stats", response_model=LabelStats, dependencies=[ManageLabels])
def label_stats(db: DbSession, user: CurrentUser, label_set_id: int | None = None):
    """Thống kê nhãn trong kho cá nhân.
    (Khai báo trước "/{label_id}" để "stats" không bị hiểu là một id.)"""
    if label_set_id is not None:
        require_set(db, label_set_id, user)
    extracted = and_(
        Document.trashed_at.is_(None), Document.status == "extracted", Document.owner_id == user.id
    )
    assigned = select(DocumentLabel.document_id)
    counts = (
        select(Label.id, Label.name, Label.label_set_id, Label.is_active, func.count(Document.id))
        .outerjoin(DocumentLabel, DocumentLabel.label_id == Label.id)
        .outerjoin(
            Document,
            and_(Document.id == DocumentLabel.document_id, extracted),
        )
        .where(Label.label_set_id.in_(accessible_ids(user)))
        .group_by(Label.id)
        .order_by(Label.name, Label.id)
    )
    if label_set_id is not None:
        counts = counts.where(Label.label_set_id == label_set_id)
        assigned = assigned.join(Label, Label.id == DocumentLabel.label_id).where(
            Label.label_set_id == label_set_id
        )
    rows = db.execute(counts).all()

    total = db.scalar(select(func.count()).select_from(Document).where(extracted))
    unlabeled = db.scalar(
        select(func.count()).select_from(Document).where(extracted, ~Document.id.in_(assigned))
    )
    return LabelStats(
        total_extracted_documents=total,
        unlabeled_documents=unlabeled,
        labels=[
            LabelStat(label_set_id=sid, label_id=i, name=n, is_active=a, labeled_documents=c)
            for i, n, sid, a, c in rows
        ],
    )


@router.get("/{label_id}", response_model=LabelOut)
def get_label(label_id: int, db: DbSession, user: CurrentUser):
    return _get_or_404(db, label_id, user)


@router.post(
    "",
    response_model=LabelOut,
    status_code=status.HTTP_201_CREATED,
)
def create_label(data: LabelCreate, db: DbSession, user: CurrentUser):
    require_set(db, data.label_set_id, user, write=True)
    _ensure_name_free(db, data.name, label_set_id=data.label_set_id)
    label = Label(**data.model_dump())
    db.add(label)
    try:
        db.commit()
    except IntegrityError:  # hai request tạo trùng tên cùng lúc
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Tên label đã tồn tại")
    db.refresh(label)
    return label


def _lock_affected_documents(db, label_id, user):
    """Label already locked. NOWAIT avoids deadlocks against document-first edits."""
    try:
        affected = db.execute(
            select(Document.id, Document.owner_id, Document.trashed_at)
            .join(DocumentLabel, DocumentLabel.document_id == Document.id)
            .where(DocumentLabel.label_id == label_id)
            .order_by(Document.id)
            .with_for_update(of=Document, nowait=True)
        ).all()
        if any(owner != user.id or trashed is not None for _, owner, trashed in affected):
            raise HTTPException(
                409, "Không thể sửa các liên kết của nhãn. Hãy tắt nhãn để giữ dữ liệu."
            )
        return [doc_id for doc_id, _, _ in affected]
    except OperationalError as exc:
        db.rollback()
        if getattr(exc.orig, "sqlstate", None) == "55P03":
            raise HTTPException(409, "Tài liệu đang được chỉnh sửa. Hãy thử lại.") from exc
        raise


def _record_taxonomy_change(db, label, ids, user, action):
    for doc_id in ids:
        labels = annotations.snapshot(db, doc_id, label.label_set_id)
        if action == "label_removed":
            labels = [entry for entry in labels if entry["label_id"] != label.id]
        annotations.draft(db, doc_id, label.label_set_id, user.id, labels, action)


@router.patch("/{label_id}", response_model=LabelOut)
def update_label(label_id: int, data: LabelUpdate, db: DbSession, user: CurrentUser):
    sid = _get_or_404(db, label_id, user).label_set_id
    require_set(db, sid, user, write=True)
    label = db.scalar(
        select(Label)
        .where(Label.id == label_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if label is None:
        raise HTTPException(404, "Không tìm thấy label")
    changes = data.model_dump(exclude_unset=True)

    # name/threshold/is_active là cột NOT NULL: không cho gửi null
    for field in ("name", "threshold", "is_active"):
        if field in changes and changes[field] is None:
            raise HTTPException(422, f"{field} không được null")
    if "name" in changes:
        _ensure_name_free(db, changes["name"], exclude_id=label_id, label_set_id=label.label_set_id)

    renamed = "name" in changes and changes["name"] != label.name
    affected = _lock_affected_documents(db, label_id, user) if renamed else []
    for field, value in changes.items():
        setattr(label, field, value)
    try:
        if affected:
            db.flush()
            _record_taxonomy_change(db, label, affected, user, "label_renamed")
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Tên label đã tồn tại")
    db.refresh(label)
    return label


@router.delete(
    "/{label_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[ManageLabels],
)
def delete_label(label_id: int, db: DbSession, user: CurrentUser, force: bool = False):
    if force and user.role != "admin":
        raise HTTPException(403, "Chỉ admin được xóa nhãn với force=true")
    sid = _get_or_404(db, label_id, user).label_set_id
    require_set(db, sid, user, write=True)
    label = db.scalar(
        select(Label)
        .where(Label.id == label_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if label is None:
        raise HTTPException(404, "Không tìm thấy label")
    affected = _lock_affected_documents(db, label_id, user)
    if affected and not force:
        raise HTTPException(
            409, "Nhãn đang được sử dụng. Hãy tắt nhãn hoặc xác nhận xóa bằng ?force=true"
        )
    if affected:
        _record_taxonomy_change(db, label, affected, user, "label_removed")
    db.delete(label)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Label is referenced by a dataset or model")
    return Response(status_code=status.HTTP_204_NO_CONTENT)
