from datetime import datetime

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Index,
    String,
    Text,
    column,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.scope import scoped_key


class Label(Base):
    __tablename__ = "labels"

    __table_args__ = (
        scoped_key("labels"),
        Index("uq_labels_set_name_ci", "label_set_id", func.lower(column("name")), unique=True),
        CheckConstraint("threshold >= 0 AND threshold <= 1", name="ck_labels_threshold"),
    )

    label_set_id: Mapped[int] = mapped_column(
        ForeignKey("label_sets.id", ondelete="RESTRICT"), default=1, server_default="1"
    )
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    description: Mapped[str | None] = mapped_column(Text)
    threshold: Mapped[float] = mapped_column(Float, default=0.5, server_default="0.5")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
