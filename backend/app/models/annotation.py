"""One current decision per document and label set, with a revision log."""

from datetime import datetime

from sqlalchemy import (
    JSON,
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class DocumentAnnotation(Base):
    __tablename__ = "document_annotations"
    __table_args__ = (
        CheckConstraint(
            "status IN ('in_progress','completed','approved','rejected')",
            name="ck_annotation_status",
        ),
        CheckConstraint("revision > 0", name="ck_annotation_revision"),
        CheckConstraint(
            "(status = 'in_progress' AND completed_at IS NULL AND reviewed_at IS NULL) OR (status = 'completed' AND completed_at IS NOT NULL AND reviewed_at IS NULL) OR (status IN ('approved','rejected') AND completed_at IS NOT NULL AND reviewed_at IS NOT NULL)",
            name="ck_annotation_times",
        ),
        CheckConstraint(
            "status <> 'rejected' OR (review_note IS NOT NULL AND length(trim(review_note)) > 0)",
            name="ck_rejection_reason",
        ),
        CheckConstraint(
            "reviewed_by IS NULL OR (reviewed_by <> completed_by AND reviewed_by <> annotated_by)",
            name="ck_no_self_review",
        ),
        Index("ix_annotation_queue", "label_set_id", "status", "document_id"),
    )
    document_id: Mapped[int] = mapped_column(
        ForeignKey("documents.id", ondelete="CASCADE"), primary_key=True
    )
    label_set_id: Mapped[int] = mapped_column(
        ForeignKey("label_sets.id", ondelete="RESTRICT"), primary_key=True
    )
    status: Mapped[str] = mapped_column(String(20))
    revision: Mapped[int]
    annotated_by: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    completed_by: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    reviewed_by: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    review_note: Mapped[str | None] = mapped_column(Text)
    confirmed_empty: Mapped[bool]
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    events: Mapped[list["AnnotationEvent"]] = relationship(
        back_populates="annotation",
        lazy="raise",
        passive_deletes=True,
        cascade="all, delete-orphan",
    )


class AnnotationEvent(Base):
    __tablename__ = "annotation_events"
    __table_args__ = (
        ForeignKeyConstraint(
            ["document_id", "label_set_id"],
            ["document_annotations.document_id", "document_annotations.label_set_id"],
            ondelete="CASCADE",
        ),
    )
    document_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    label_set_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    revision: Mapped[int] = mapped_column(primary_key=True)
    prediction_id: Mapped[int | None] = mapped_column(
        ForeignKey("predictions.id", name="fk_event_prediction", ondelete="SET NULL"), index=True
    )
    # Only a new, explicit submission can authorize this exact text and revision.
    shared_text_sha256: Mapped[str | None] = mapped_column(String(64))
    action: Mapped[str] = mapped_column(String(30))
    status: Mapped[str] = mapped_column(String(20))
    actor_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    note: Mapped[str | None] = mapped_column(Text)
    labels: Mapped[list[dict]] = mapped_column(JSON)
    confirmed_empty: Mapped[bool]
    annotation: Mapped[DocumentAnnotation] = relationship(back_populates="events")


class TrainingContribution(Base):
    """An explicit grant references one immutable submission, never live personal labels."""

    __tablename__ = "training_contributions"
    document_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    label_set_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    revision: Mapped[int] = mapped_column(primary_key=True)
    status: Mapped[str] = mapped_column(String(20))
    decision_revision: Mapped[int | None]
    withdrawn_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    __table_args__ = (
        ForeignKeyConstraint(
            ["document_id", "label_set_id", "revision"],
            [
                "annotation_events.document_id",
                "annotation_events.label_set_id",
                "annotation_events.revision",
            ],
            ondelete="CASCADE",
        ),
        CheckConstraint(
            "status IN ('completed','approved','rejected','reopened')",
            name="ck_contribution_status",
        ),
        Index(
            "uq_active_contribution",
            "document_id",
            "label_set_id",
            unique=True,
            postgresql_where=withdrawn_at.is_(None) & status.in_(["completed", "approved"]),
            sqlite_where=withdrawn_at.is_(None) & status.in_(["completed", "approved"]),
        ),
        Index("ix_contribution_queue", "label_set_id", "status", "document_id"),
    )
