from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    false,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.scope import inherited_scope, scoped_fk, scoped_key


class Dataset(Base):
    __tablename__ = "datasets"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    label_set_id: Mapped[int] = mapped_column(ForeignKey("label_sets.id", ondelete="RESTRICT"))
    name: Mapped[str] = mapped_column(String(100))
    __table_args__ = (
        scoped_key("datasets"),
        UniqueConstraint("label_set_id", "name"),
    )


class DatasetVersion(Base):
    __tablename__ = "dataset_versions"
    label_set_id: Mapped[int] = inherited_scope(Dataset, "dataset_id")
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    dataset_id: Mapped[int] = mapped_column(BigInteger)
    withdrawal_affected: Mapped[bool] = mapped_column(server_default=false())
    source_verified: Mapped[bool] = mapped_column(server_default=false())
    version: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(20), default="draft", server_default="draft")
    __table_args__ = (
        scoped_key("dataset_versions"),
        scoped_fk("dataset_versions", "dataset_id", "datasets"),
        UniqueConstraint("dataset_id", "version"),
        CheckConstraint("status IN ('draft','frozen')"),
        CheckConstraint("version > 0"),
    )


class DatasetItem(Base):
    __tablename__ = "dataset_items"
    label_set_id: Mapped[int] = inherited_scope(DatasetVersion, "dataset_version_id")
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    dataset_version_id: Mapped[int] = mapped_column(BigInteger)
    document_id: Mapped[int] = mapped_column(ForeignKey("documents.id", ondelete="RESTRICT"))
    submission_revision: Mapped[int | None]
    text_snapshot: Mapped[str] = mapped_column(Text)
    split: Mapped[str] = mapped_column(String(20))
    __table_args__ = (
        scoped_key("dataset_items"),
        Index("ix_dataset_item_contribution", "document_id", "label_set_id", "submission_revision"),
        ForeignKeyConstraint(
            ["document_id", "label_set_id", "submission_revision"],
            [
                "training_contributions.document_id",
                "training_contributions.label_set_id",
                "training_contributions.revision",
            ],
            name="fk_item_contribution",
            ondelete="RESTRICT",
        ),
        scoped_fk("dataset_items", "dataset_version_id", "dataset_versions"),
        UniqueConstraint("dataset_version_id", "document_id"),
        CheckConstraint("split IN ('train','validation','test')"),
    )


class DatasetItemLabel(Base):
    __tablename__ = "dataset_item_labels"
    label_set_id: Mapped[int] = inherited_scope(DatasetItem, "item_id")
    item_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    label_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    name_snapshot: Mapped[str] = mapped_column(String(100))
    __table_args__ = (
        scoped_fk("dataset_item_labels", "item_id", "dataset_items"),
        scoped_fk("dataset_item_labels", "label_id", "labels"),
    )
