"""Owner-only originals, reversible trash and recoverable online deletion."""

import hashlib
from datetime import datetime, timezone
from urllib.parse import quote

from fastapi import HTTPException, Response
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.core.config import settings
from app.models import DatasetItem, Document, ModelVersion, TrainingContribution
from app.services.documents import UPLOAD_SUBDIR, absolute_path

COPIES = "Bản sao lưu và bản đã xuất không tự xóa. Chưa xác định ngày xóa các bản này."
TYPES = {
    "pdf": "application/pdf",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "txt": "text/plain",
}


def checked_path(doc):
    root = settings.storage_dir.resolve()
    path = absolute_path(doc)
    if path.is_symlink() or path.resolve().parent != root / UPLOAD_SUBDIR:
        raise HTTPException(409, "Vị trí tệp không hợp lệ")
    return path


def original(doc):
    path = checked_path(doc)
    try:
        data = path.read_bytes()
    except OSError as exc:
        raise HTTPException(409, "Không đọc được bản gốc") from exc
    if hashlib.sha256(data).hexdigest() != doc.content_hash:
        raise HTTPException(409, "Nội dung tệp không khớp bản gốc")
    name = doc.filename
    if not name.lower().endswith("." + doc.file_type):
        name += "." + doc.file_type
    return Response(
        data,
        media_type=TYPES[doc.file_type],
        headers={
            "Cache-Control": "private, no-store",
            "X-Content-Type-Options": "nosniff",
            "Content-Disposition": "attachment; filename*=UTF-8''" + quote(name, safe=""),
        },
    )


def discard(db, doc):
    doc.trashed_at = datetime.now(timezone.utc)
    if doc.status in ("uploaded", "extracting"):
        doc.status = "failed"
        doc.extraction_token = None
        doc.extraction_started_at = None
        doc.error_message = "Đã dừng trích xuất. Khôi phục rồi trích xuất lại."
    db.commit()


def trashed(db, user, doc_id):
    doc = db.scalar(
        select(Document)
        .where(
            Document.owner_id == user.id, Document.id == doc_id, Document.trashed_at.is_not(None)
        )
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if doc is None:
        raise HTTPException(404, "Không tìm thấy tài liệu trong thùng rác")
    return doc


def restore(db, doc):
    if doc.purge_pending:
        raise HTTPException(409, "Đang xóa khỏi kho trực tuyến, không thể khôi phục")
    if doc.folder and not db.scalar(
        select(Document.id)
        .where(
            Document.owner_id == doc.owner_id,
            Document.folder == doc.folder,
            Document.trashed_at.is_(None),
        )
        .limit(1)
    ):
        doc.folder = None
    doc.trashed_at = None
    db.commit()
    db.refresh(doc)
    return doc


def retention(db, doc):
    versions = select(DatasetItem.dataset_version_id).where(DatasetItem.document_id == doc.id)
    count = db.scalar(select(func.count()).select_from(versions.subquery()))
    models = db.scalar(
        select(func.count(ModelVersion.id)).where(ModelVersion.dataset_version_id.in_(versions))
    )
    grants = db.scalar(
        select(func.count())
        .select_from(TrainingContribution)
        .where(TrainingContribution.document_id == doc.id)
    )
    message = (
        "Giữ bản gốc, nội dung, lịch sử và các bản chụp để đối chiếu khi còn tham chiếu. Chưa có ngày xóa."
        if count
        else "Có thể xóa bản gốc, nội dung, nhãn, dự đoán và lịch sử của tài liệu khỏi kho trực tuyến."
    )
    return dict(
        blocked=bool(count),
        dataset_versions=count,
        models=models,
        contributions=grants,
        delete_at=None,
        message=message,
        copies=COPIES,
    )


def purge(db, user, doc_id):
    doc = trashed(db, user, doc_id)
    info = retention(db, doc)
    if info["blocked"]:
        raise HTTPException(409, info)
    checked_path(doc)
    # Commit the irreversible intent before touching storage. A retry can finish
    # after an I/O error or crash without ever restoring a missing file.
    if not doc.purge_pending:
        doc.purge_pending = True
        db.commit()
        doc = trashed(db, user, doc_id)
    path = checked_path(doc)
    db.delete(doc)
    try:
        db.flush()
        path.unlink(missing_ok=True)
        db.commit()
    except (IntegrityError, OSError) as exc:
        db.rollback()
        raise HTTPException(
            409, "Chưa xóa xong. Kiểm tra kho lưu trữ và thử lại trong thùng rác."
        ) from exc
    return dict(online_removed=True, copies=COPIES)
