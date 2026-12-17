from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class DocumentLabel(Base):
    """Nhãn hiện hành. Chỉ kết quả approved mới dùng làm dữ liệu đã duyệt.
    Dự đoán của AI nằm ở bảng predictions riêng, không bao giờ ghi vào đây."""

    __tablename__ = "document_labels"
    __table_args__ = (
        Index("ix_document_labels_label_id", "label_id"),
        CheckConstraint(
            "source IN ('manual','imported','legacy')", name="ck_document_label_source"
        ),
    )

    document_id: Mapped[int] = mapped_column(
        ForeignKey("documents.id", ondelete="CASCADE"), primary_key=True
    )
    label_id: Mapped[int] = mapped_column(
        ForeignKey("labels.id", ondelete="CASCADE"), primary_key=True
    )
    labeled_by: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    labeled_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    source: Mapped[str] = mapped_column(String(16), default="manual", server_default="legacy")
