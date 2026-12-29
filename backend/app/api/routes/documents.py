import hmac
import time
import unicodedata
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from typing import Annotated, Literal

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    File,
    Header,
    HTTPException,
    Query,
    Request,
    Response,
    UploadFile,
    status,
)
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import case, func, select
from sqlalchemy.orm import Session, sessionmaker

from app.api.deps import CurrentUser, DbSession
from app.core.config import settings
from app.core.database import get_session_factory
from app.models import DatasetItem, TrainingContribution
from app.models.document import Document, DocumentContent
from app.models.document_label import DocumentLabel
from app.schemas.document import DocumentContentOut, DocumentList, DocumentOut
from app.services import documents as service
from app.services import lifecycle, organization
from app.services.extraction import normalize_text
from app.services.library import matching_documents, search_clause

router = APIRouter(prefix="/documents", tags=["documents"])

SessionFactory = Annotated[sessionmaker[Session], Depends(get_session_factory)]
MULTIPART_OVERHEAD = 1024 * 1024  # phần header của multipart ngoài nội dung file


@router.post("", response_model=DocumentOut, status_code=status.HTTP_201_CREATED)
def upload_document(
    file: Annotated[UploadFile, File()],
    db: DbSession,
    user: CurrentUser,
    background: BackgroundTasks,
    session_factory: SessionFactory,
    content_length: Annotated[int | None, Header()] = None,
):
    # Từ chối sớm nếu client khai báo dung lượng quá lớn. Header có thể bị giả,
    # nên save_upload vẫn đếm byte thực tế. Với production, đặt thêm giới hạn ở
    # reverse proxy (vd nginx client_max_body_size).
    if content_length and content_length > settings.max_upload_bytes + MULTIPART_OVERHEAD:
        raise HTTPException(413, "File quá lớn")

    document = service.save_upload(db, user, file, queued=not settings.inline_extraction)
    if settings.inline_extraction:
        background.add_task(service.process_document, document.id, session_factory)
    return document  # status "uploaded"; client theo dõi qua GET /documents/{id}


@router.get("", response_model=DocumentList)
def list_documents(
    db: DbSession,
    user: CurrentUser,
    status_filter: Annotated[str | None, Query(alias="status")] = None,
    search: Annotated[str | None, Query(max_length=255)] = None,
    label_id: Annotated[list[int] | None, Query(max_length=100)] = None,
    label_mode: Literal["any", "all"] = "any",
    folder: Annotated[str | None, Query(max_length=100)] = None,
    favorite: bool | None = None,
    labeled: Annotated[
        bool | None, Query(description="true: đã có nhãn, false: chưa có nhãn nào")
    ] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    conditions = [Document.owner_id == user.id, Document.trashed_at.is_(None)]
    if status_filter:
        conditions.append(Document.status == status_filter)
    statement = select(Document)
    if folder is not None:
        if "\x00" in folder:
            raise HTTPException(422, "Thư mục không hợp lệ")
        conditions.append(Document.folder == (folder or None))
    if favorite is not None:
        conditions.append(Document.favorite == favorite)
    if search and search.strip():
        if "\x00" in search:
            raise HTTPException(422, "Từ khóa không hợp lệ")
        match, snippet = search_clause(db, search)
        statement = statement.outerjoin(
            DocumentContent,
            (DocumentContent.document_id == Document.id) & (Document.status == "extracted"),
        ).add_columns(snippet)
        conditions.append(match)
    if label_id:
        conditions.append(matching_documents(label_id, label_mode))
    if labeled is not None:
        has_label = Document.id.in_(select(DocumentLabel.document_id))
        conditions.append(has_label if labeled else ~has_label)

    statement = statement.where(*conditions)
    total = db.scalar(statement.with_only_columns(func.count(), maintain_column_froms=True))
    rows = db.execute(
        statement.order_by(Document.created_at.desc(), Document.id.desc())
        .limit(limit)
        .offset(offset)
    )
    items = []
    for row in rows:
        item = DocumentOut.model_validate(row[0])
        if len(row) > 1:
            item.snippet = row[1]
        items.append(item)
    return DocumentList(items=items, total=total)


@router.get("/organization/{sid}")
def organization_overview(
    sid: int, db: DbSession, user: CurrentUser, response: Response, request: Request
):
    response.headers["Cache-Control"] = "no-store"
    return organization.overview(db, user, sid, getattr(request.app.state, "encoder", None))


@router.get("/folders")
def folders(db: DbSession, user: CurrentUser):
    return db.scalars(
        select(Document.folder)
        .where(
            Document.owner_id == user.id,
            Document.trashed_at.is_(None),
            Document.folder.is_not(None),
        )
        .distinct()
        .order_by(Document.folder)
    ).all()


class LibraryEdit(BaseModel):
    model_config = ConfigDict(extra="forbid")
    filename: str | None = Field(default=None, max_length=255)
    folder: str | None = Field(default=None, max_length=100)
    favorite: bool | None = None

    @field_validator("filename", "folder")
    @classmethod
    def valid_name(cls, value):
        if value is None:
            return None
        name = unicodedata.normalize("NFC", value.strip())
        if not name or name in {".", ".."} or service.clean_filename(name) != name:
            raise ValueError("Tên không hợp lệ")
        return name


@router.patch("/{document_id}", response_model=DocumentOut)
def organize(document_id: int, body: LibraryEdit, db: DbSession, user: CurrentUser):
    document = service.get_accessible_document(db, user, document_id, for_update=True)
    if "filename" in body.model_fields_set:
        if not body.filename:
            raise HTTPException(422, "Cần tên tài liệu")
        document.filename = body.filename
    if "folder" in body.model_fields_set:
        document.folder = body.folder
    if "favorite" in body.model_fields_set:
        if body.favorite is None:
            raise HTTPException(422, "Cần trạng thái yêu thích")
        document.favorite = body.favorite
    db.commit()
    db.refresh(document)
    return document


@router.get("/activity")
def activity(db: DbSession, user: CurrentUser):
    """Daily uploads of visible documents, using Vietnam local dates."""
    zone = timezone(timedelta(hours=7))
    today = datetime.now(zone).replace(hour=0, minute=0, second=0, microsecond=0)
    days = [today - timedelta(days=i) for i in range(6, -1, -1)]
    starts = [day.astimezone(timezone.utc) for day in days]
    stmt = select(
        *[
            func.count(case((Document.created_at < start + timedelta(days=1), 1)))
            for start in starts
        ]
    ).where(
        Document.trashed_at.is_(None),
        Document.created_at >= starts[0],
        Document.owner_id == user.id,
    )
    counts = db.execute(stmt).one()
    return [
        {"day": day.date(), "count": counts[i] - (counts[i - 1] if i else 0)}
        for i, day in enumerate(days)
    ]


@router.get("/trash", response_model=DocumentList)
def trash(
    db: DbSession,
    user: CurrentUser,
    limit: Annotated[int, Query(ge=1, le=100)] = 12,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    stmt = select(Document).where(Document.owner_id == user.id, Document.trashed_at.is_not(None))
    total = db.scalar(stmt.with_only_columns(func.count(), maintain_column_froms=True))
    items = db.scalars(
        stmt.order_by(Document.trashed_at.desc(), Document.id.desc()).limit(limit).offset(offset)
    ).all()
    return DocumentList(items=items, total=total)


def ticket(doc, expires):
    data = f"download:{doc.owner_id}:{doc.id}:{doc.content_hash}:{expires}"
    return hmac.digest(settings.secret_key.encode(), data.encode(), "sha256").hex()


@router.post("/{document_id}/download-link")
def download_link(document_id: int, db: DbSession, user: CurrentUser, response: Response):
    doc = service.get_accessible_document(db, user, document_id)
    expires = int(time.time()) + 60
    response.headers["Cache-Control"] = "no-store"
    return dict(
        url=f"/api/documents/{doc.id}/download?expires={expires}&signature={ticket(doc, expires)}",
        expires=expires,
    )


@router.get("/{document_id}/download")
def download(
    document_id: int,
    db: DbSession,
    user: CurrentUser,
    expires: int,
    signature: Annotated[str, Query(pattern="^[0-9a-f]{64}$")],
):
    doc = service.get_accessible_document(db, user, document_id, for_update=True)
    if expires <= int(time.time()) or not hmac.compare_digest(ticket(doc, expires), signature):
        raise HTTPException(403, "Liên kết không hợp lệ hoặc đã hết hạn")
    return lifecycle.original(doc)


@router.get("/{document_id}/original")
def original(document_id: int, db: DbSession, user: CurrentUser):
    return lifecycle.original(
        service.get_accessible_document(db, user, document_id, for_update=True)
    )


@router.post("/{document_id}/restore", response_model=DocumentOut)
def restore(document_id: int, db: DbSession, user: CurrentUser):
    return lifecycle.restore(db, lifecycle.trashed(db, user, document_id))


@router.get("/{document_id}/retention")
def retention(document_id: int, db: DbSession, user: CurrentUser):
    return lifecycle.retention(db, lifecycle.trashed(db, user, document_id))


@router.delete("/{document_id}/purge")
def purge(document_id: int, db: DbSession, user: CurrentUser, confirm: bool = False):
    if not confirm:
        raise HTTPException(400, "Cần xác nhận xóa vĩnh viễn khỏi kho trực tuyến")
    return lifecycle.purge(db, user, document_id)


@router.get("/{document_id}", response_model=DocumentOut)
def get_document(document_id: int, db: DbSession, user: CurrentUser):
    return service.get_accessible_document(db, user, document_id)


@router.get("/{document_id}/content", response_model=DocumentContentOut)
def get_document_content(document_id: int, db: DbSession, user: CurrentUser):
    document = service.get_accessible_document(db, user, document_id)
    content = db.get(DocumentContent, document.id)
    if document.status != "extracted" or content is None:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            f"Nội dung chưa sẵn sàng (trạng thái: {document.status})",
        )
    return content


@router.post("/{document_id}/reextract", response_model=DocumentOut)
def reextract_document(
    document_id: int,
    db: DbSession,
    user: CurrentUser,
    background: BackgroundTasks,
    session_factory: SessionFactory,
):
    """Nhận lại tài liệu lỗi, chưa xử lý hoặc đang trích xuất quá hạn."""
    document = service.get_accessible_document(db, user, document_id, for_update=True)
    if not settings.inline_extraction:
        if document.status != "failed":
            raise HTTPException(409, "Chỉ thử lại tác vụ đã dừng")
        document.extraction_attempts = 0
        document.status = "uploaded"
        document.error_message = None
        db.commit()
        db.refresh(document)
        return document
    token = service.claim_extraction(db, document_id)
    if token is None:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "Tài liệu đã xử lý xong hoặc đang được trích xuất",
        )
    db.refresh(document)
    background.add_task(service.process_document, document.id, session_factory, token)
    return document


class Correction(BaseModel):
    text: str = Field(min_length=1, max_length=settings.max_text_chars)
    expected_revision: str = Field(min_length=64, max_length=64)


@router.patch("/{document_id}/content", response_model=DocumentContentOut)
def correct(document_id: int, data: Correction, db: DbSession, user: CurrentUser):
    doc = service.get_accessible_document(db, user, document_id, for_update=True)
    content = db.get(DocumentContent, document_id)
    if doc.status != "extracted" or not content or not content.meta.get("ocr_pages"):
        raise HTTPException(409, "Chỉ sửa văn bản đã nhận dạng OCR")
    if sha256(content.text.encode()).hexdigest() != data.expected_revision:
        raise HTTPException(409, "Nội dung đã thay đổi, vui lòng tải lại")
    if db.scalar(
        select(DatasetItem.id).where(DatasetItem.document_id == document_id).limit(1)
    ) or db.scalar(
        select(TrainingContribution.revision)
        .where(
            TrainingContribution.document_id == document_id,
            TrainingContribution.withdrawn_at.is_(None),
            TrainingContribution.status.in_(["approved", "completed"]),
        )
        .limit(1)
    ):
        raise HTTPException(409, "Không sửa khi còn bản gửi duyệt hoặc tham chiếu dataset")
    text = normalize_text(data.text)
    if not text:
        raise HTTPException(422, "Không được để trống văn bản")
    content.text = text
    # Whole-text correction invalidates the PDF page boundaries.
    content.meta.pop("page_starts", None)
    content.meta = {
        **content.meta,
        "text_revision": sha256(text.encode()).hexdigest(),
        "corrected": True,
        "char_count": len(text),
        "word_count": len(text.split()),
    }
    db.commit()
    db.refresh(content)
    return content


@router.post("/{document_id}/cancel", response_model=DocumentOut)
def cancel(document_id: int, db: DbSession, user: CurrentUser):
    doc = service.get_accessible_document(db, user, document_id, for_update=True)
    if doc.status not in ("uploaded", "extracting"):
        raise HTTPException(409, "Tác vụ không còn chạy")
    doc.status = "failed"
    doc.extraction_token = doc.extraction_started_at = None
    doc.error_message = "Đã hủy"
    db.commit()
    db.refresh(doc)
    return doc


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(document_id: int, db: DbSession, user: CurrentUser):
    lifecycle.discard(db, service.get_accessible_document(db, user, document_id, for_update=True))
    return Response(status_code=status.HTTP_204_NO_CONTENT)
