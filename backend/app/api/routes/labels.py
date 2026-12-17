from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import and_, func, select
from sqlalchemy.exc import IntegrityError, OperationalError

from app.api.deps import CurrentUser, DbSession, require_role
from app.models.document import Document
from app.models.document_label import DocumentLabel
from app.models.label import Label
from app.models.label_set import LabelSet
from app.schemas.label import LabelCreate, LabelOut, LabelStat, LabelStats, LabelUpdate
from app.services import annotations

router = APIRouter(prefix="/labels", tags=["labels"])

# Ai cũng đọc được (khi đã đăng nhập); chỉ admin mới được sửa label.
ManageLabels = Depends(require_role("admin"))


def _get_or_404(db: DbSession, label_id: int) -> Label:
    label = db.get(Label, label_id)
    if label is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy label")
    return label


def _ensure_name_free(
    db: DbSession, name: str, exclude_id: int | None = None, label_set_id: int = 1
) -> None:
    query = select(Label.id).where(
        func.lower(Label.name) == name.lower(), Label.label_set_id == label_set_id
    )
    if exclude_id is not None:
        query = query.where(Label.id != exclude_id)
    if db.scalar(query) is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "Tên label đã tồn tại")


@router.get("", response_model=list[LabelOut])
def list_labels(
    db: DbSession, _: CurrentUser, active_only: bool = False, label_set_id: int | None = None
):
    query = select(Label).order_by(Label.name)
    if label_set_id is not None:
        query = query.where(Label.label_set_id == label_set_id)
    if active_only:
        query = query.where(Label.is_active)
    return db.scalars(query).all()


@router.get("/stats", response_model=LabelStats, dependencies=[ManageLabels])
def label_stats(db: DbSession, label_set_id: int | None = None):
    """Thống kê dữ liệu huấn luyện: mỗi label có bao nhiêu tài liệu đã gán nhãn.
    (Khai báo trước "/{label_id}" để "stats" không bị hiểu là một id.)"""
    if label_set_id is not None and db.get(LabelSet, label_set_id) is None:
        raise HTTPException(404, "Không tìm thấy bộ nhãn")
    assigned = select(DocumentLabel.document_id)
    counts = (
        select(Label.id, Label.name, Label.label_set_id, Label.is_active, func.count(Document.id))
        .outerjoin(DocumentLabel, DocumentLabel.label_id == Label.id)
        .outerjoin(
            Document,
            and_(Document.id == DocumentLabel.document_id, Document.status == "extracted"),
        )
        .group_by(Label.id)
        .order_by(Label.name, Label.id)
    )
    if label_set_id is not None:
        counts = counts.where(Label.label_set_id == label_set_id)
        assigned = assigned.join(Label, Label.id == DocumentLabel.label_id).where(
            Label.label_set_id == label_set_id
        )
    rows = db.execute(counts).all()

    extracted = Document.status == "extracted"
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
def get_label(label_id: int, db: DbSession, _: CurrentUser):
    return _get_or_404(db, label_id)


@router.post(
    "",
    response_model=LabelOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[ManageLabels],
)
def create_label(data: LabelCreate, db: DbSession):
    if db.get(LabelSet, data.label_set_id) is None:
        raise HTTPException(404, "Label set not found")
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


def _lock_affected_documents(db, label_id):
    """Label already locked. NOWAIT avoids deadlocks against document-first edits."""
    try:
        return db.scalars(
            select(Document.id)
            .join(DocumentLabel, DocumentLabel.document_id == Document.id)
            .where(DocumentLabel.label_id == label_id)
            .order_by(Document.id)
            .with_for_update(of=Document, nowait=True)
        ).all()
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


@router.patch("/{label_id}", response_model=LabelOut, dependencies=[ManageLabels])
def update_label(label_id: int, data: LabelUpdate, db: DbSession, user: CurrentUser):
    label = db.scalar(select(Label).where(Label.id == label_id).with_for_update())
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
    affected = _lock_affected_documents(db, label_id) if renamed else []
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
    label = db.scalar(select(Label).where(Label.id == label_id).with_for_update())
    if label is None:
        raise HTTPException(404, "Không tìm thấy label")
    in_use = db.scalar(
        select(func.count()).select_from(DocumentLabel).where(DocumentLabel.label_id == label_id)
    )
    if in_use and not force:
        # Xóa label sẽ xóa luôn các nhãn đã gán (ON DELETE CASCADE), tức là mất
        # dữ liệu huấn luyện. Bắt buộc xác nhận rõ ràng bằng ?force=true.
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            f"Label đang được gán cho {in_use} tài liệu. Hãy tắt label "
            "(is_active=false) để giữ dữ liệu, hoặc xóa kèm nhãn đã gán bằng ?force=true",
        )
    if in_use:
        _record_taxonomy_change(
            db, label, _lock_affected_documents(db, label_id), user, "label_removed"
        )
    db.delete(label)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Label is referenced by a dataset or model")
    return Response(status_code=status.HTTP_204_NO_CONTENT)
