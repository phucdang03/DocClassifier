from datetime import datetime

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

FILE_TYPES = ("pdf", "docx", "txt")
DOC_STATUSES = ("uploaded", "extracting", "extracted", "failed")


class Document(Base):
    __tablename__ = "documents"
    __table_args__ = (
        UniqueConstraint("owner_id", "content_hash", name="uq_documents_owner_hash"),
        CheckConstraint("file_type IN ('pdf', 'docx', 'txt')", name="ck_documents_file_type"),
        CheckConstraint(
            "status IN ('uploaded', 'extracting', 'extracted', 'failed')",
            name="ck_documents_status",
        ),
        Index("ix_documents_owner_id", "owner_id"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    filename: Mapped[str] = mapped_column(String(255))  # tên hiển thị (đã làm sạch)
    trashed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    purge_pending: Mapped[bool] = mapped_column(default=False, server_default="false")
    folder: Mapped[str | None] = mapped_column(String(100))
    favorite: Mapped[bool] = mapped_column(default=False, server_default="false")
    file_type: Mapped[str] = mapped_column(String(10))
    file_size: Mapped[int] = mapped_column(BigInteger)
    storage_path: Mapped[str] = mapped_column(Text)  # tương đối so với storage_dir
    content_hash: Mapped[str] = mapped_column(String(64))  # SHA-256, chống upload trùng
    status: Mapped[str] = mapped_column(String(20), default="uploaded", server_default="uploaded")
    extraction_started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    extraction_attempts: Mapped[int | None]
    extraction_token: Mapped[str | None] = mapped_column(String(32))
    error_message: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    # Chỉ để ĐỌC (hiển thị nhãn kèm tài liệu). Việc gán/bỏ nhãn đi qua
    # DocumentLabel trong services/document_labels.py.
    labels: Mapped[list["Label"]] = relationship(  # noqa: F821
        "Label",
        secondary="document_labels",
        viewonly=True,
        lazy="selectin",
        order_by="Label.name",
    )


class DocumentContent(Base):
    __tablename__ = "document_contents"

    document_id: Mapped[int] = mapped_column(
        ForeignKey("documents.id", ondelete="CASCADE"), primary_key=True
    )
    text: Mapped[str] = mapped_column(Text)
    title: Mapped[str | None] = mapped_column(String(500))
    # "metadata" là tên dành riêng của SQLAlchemy nên thuộc tính đặt là "meta"
    meta: Mapped[dict] = mapped_column("metadata", JSONB, default=dict, server_default="{}")
