"""Nghiệp vụ tài liệu: nhận upload an toàn, lưu file, chạy trích xuất nền."""

import hashlib
import logging
import re
import unicodedata
import uuid
import zipfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

from fastapi import HTTPException, UploadFile, status
from sqlalchemy import or_, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings
from app.models.document import Document, DocumentContent
from app.models.user import User
from app.services.extraction import ExtractionError, extract

logger = logging.getLogger(__name__)


ALLOWED_TYPES = {"pdf", "docx", "txt"}
CHUNK = 1024 * 1024
UPLOAD_SUBDIR = "uploads"


def absolute_path(document: Document) -> Path:
    return settings.storage_dir / document.storage_path


def get_accessible_document(
    db: Session, user: User, document_id: int, *, for_update: bool = False
) -> Document:
    """Lấy tài liệu mà user được phép truy cập, nếu không thì 404 (không phải 403,
    để không lộ sự tồn tại của tài liệu người khác). for_update khóa dòng này tới hết
    transaction, dùng khi cần ghi để các request song song trên cùng tài liệu phải xếp hàng."""
    query = select(Document).where(Document.id == document_id)
    if user.role != "admin":
        query = query.where(Document.owner_id == user.id)
    if for_update:
        query = query.with_for_update()
    document = db.scalar(query)
    if document is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy tài liệu")
    return document


def get_managed_document(db: Session, user: User, document_id: int) -> Document:
    document = get_accessible_document(db, user, document_id)
    if user.id != document.owner_id and user.role != "admin":
        raise HTTPException(403, "Chỉ chủ tài liệu hoặc admin được thực hiện thao tác này")
    return document


# ---------------------------------------------------------------- kiểm tra file


def clean_filename(raw: str | None) -> str:
    """Tên chỉ để hiển thị. File lưu trên đĩa dùng tên ngẫu nhiên, không dùng tên này."""
    name = (raw or "").replace("\\", "/").split("/")[-1]  # bỏ đường dẫn
    name = unicodedata.normalize("NFC", name)
    name = re.sub(r"[\x00-\x1f\x7f]", "", name).strip()
    return name[:255]


def _matches_signature(path: Path, file_type: str) -> bool:
    """Không tin Content-Type/đuôi file do client gửi: kiểm tra nội dung thật."""
    with path.open("rb") as f:
        head = f.read(8192)
    if file_type == "pdf":
        return head.startswith(b"%PDF-")
    if file_type == "docx":
        if not head.startswith(b"PK\x03\x04"):
            return False
        try:
            with zipfile.ZipFile(path) as zf:
                return "word/document.xml" in zf.namelist()
        except zipfile.BadZipFile:
            return False
    if file_type == "txt":
        if head.startswith((b"\xff\xfe", b"\xfe\xff")):  # UTF-16 có BOM
            return True
        return b"\x00" not in head  # nhị phân thường chứa NUL
    return False


# ---------------------------------------------------------------- upload


def save_upload(db: Session, owner: User, upload: UploadFile) -> Document:
    display_name = clean_filename(upload.filename)
    file_type = Path(display_name).suffix.lower().lstrip(".")
    if file_type not in ALLOWED_TYPES:
        raise HTTPException(
            status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            "Chỉ hỗ trợ file .pdf, .docx, .txt",
        )

    relative = f"{UPLOAD_SUBDIR}/{uuid.uuid4().hex}.{file_type}"
    target = settings.storage_dir / relative
    target.parent.mkdir(parents=True, exist_ok=True)

    sha, size = hashlib.sha256(), 0
    try:
        with target.open("wb") as out:
            while chunk := upload.file.read(CHUNK):
                size += len(chunk)
                if size > settings.max_upload_bytes:
                    raise HTTPException(
                        413,
                        f"File vượt quá {settings.max_upload_bytes // (1024 * 1024)} MB",
                    )
                sha.update(chunk)
                out.write(chunk)

        if size == 0:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "File rỗng")
        if not _matches_signature(target, file_type):
            raise HTTPException(
                status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
                f"Nội dung file không đúng định dạng .{file_type}",
            )

        digest = sha.hexdigest()
        existing = db.scalar(
            select(Document.id).where(
                Document.owner_id == owner.id, Document.content_hash == digest
            )
        )
        if existing is not None:
            raise _duplicate(existing)

        document = Document(
            owner_id=owner.id,
            filename=display_name or f"document.{file_type}",
            file_type=file_type,
            file_size=size,
            storage_path=relative,
            content_hash=digest,
        )
        db.add(document)
        try:
            db.commit()
        except IntegrityError:  # hai request upload cùng file chạy song song
            db.rollback()
            existing = db.scalar(
                select(Document.id).where(
                    Document.owner_id == owner.id, Document.content_hash == digest
                )
            )
            if existing is None:
                raise
            raise _duplicate(existing)
    except BaseException:
        target.unlink(missing_ok=True)
        raise

    # Bản ghi đã được commit. Lỗi đọc lại không được phép xóa file đã lưu.
    db.refresh(document)
    return document


def _duplicate(existing_id: int | None) -> HTTPException:
    return HTTPException(
        status.HTTP_409_CONFLICT,
        {"message": "Bạn đã upload file này rồi", "document_id": existing_id},
    )


# ---------------------------------------------------------------- trích xuất nền


def _cutoff() -> datetime:
    return datetime.now(timezone.utc) - timedelta(seconds=settings.extraction_timeout_seconds)


def _expired_extraction(cutoff: datetime):
    return (Document.status == "extracting") & or_(
        Document.extraction_started_at.is_(None), Document.extraction_started_at <= cutoff
    )


def recover_expired(db: Session) -> int:
    """Thu hồi cả tệp đã lưu nhưng tác vụ nền chưa kịp nhận trước khi dịch vụ dừng."""
    cutoff = _cutoff()
    abandoned = (Document.status == "uploaded") & (Document.created_at <= cutoff)
    result = db.execute(
        update(Document)
        .where(or_(abandoned, _expired_extraction(cutoff)))
        .values(
            status="failed",
            extraction_token=None,
            extraction_started_at=None,
            error_message="Trích xuất quá hạn. Hãy yêu cầu trích xuất lại.",
        )
        .execution_options(synchronize_session=False)
    )
    db.commit()
    return result.rowcount


def claim_extraction(db: Session, document_id: int) -> str | None:
    """Một UPDATE có điều kiện để chỉ một tác vụ nhận được quyền ghi."""
    token = uuid.uuid4().hex
    claimed = db.scalar(
        update(Document)
        .where(
            Document.id == document_id,
            or_(Document.status.in_(["failed", "uploaded"]), _expired_extraction(_cutoff())),
        )
        .values(
            status="extracting",
            extraction_started_at=datetime.now(timezone.utc),
            extraction_token=token,
            error_message=None,
        )
        .returning(Document.id)
        .execution_options(synchronize_session=False)
    )
    db.commit()
    return token if claimed is not None else None


def process_document(
    document_id: int, session_factory: sessionmaker[Session], token: str | None = None
) -> None:
    """Không giữ transaction khi đọc file. Chỉ lượt chạy hiện tại được ghi kết quả."""
    with session_factory() as db:
        if token is None:
            token = claim_extraction(db, document_id)
        if token is None:
            return
        current = (
            (Document.id == document_id)
            & (Document.status == "extracting")
            & (Document.extraction_token == token)
        )
        row = db.execute(select(Document.storage_path, Document.file_type).where(current)).first()
        if row is None:
            return
        db.rollback()
        try:
            result = extract(settings.storage_dir / row.storage_path, row.file_type)
        except ExtractionError as exc:
            error = str(exc)
        except Exception:
            logger.exception("Trích xuất thất bại, document_id=%s", document_id)
            error = "Lỗi không xác định khi trích xuất"
        else:
            error = None

        # So sánh token và ghi trạng thái trong cùng giao dịch với nội dung.
        accepted = db.scalar(
            update(Document)
            .where(current)
            .values(
                status="failed" if error is not None else "extracted",
                error_message=error,
                extraction_token=None,
                extraction_started_at=None,
            )
            .returning(Document.id)
        )
        if accepted is None:
            return
        if error is None:
            content = db.get(DocumentContent, document_id)
            if content is None:
                content = DocumentContent(document_id=document_id)
                db.add(content)
            content.text = result.text
            content.title = result.title
            content.meta = result.metadata
        db.commit()


def delete_document(db: Session, document: Document) -> None:
    path = absolute_path(document)
    db.delete(document)  # document_contents bị xóa theo (ON DELETE CASCADE)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Document is referenced by a dataset")
    path.unlink(missing_ok=True)  # xóa file sau khi DB đã commit thành công
