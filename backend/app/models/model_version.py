from sqlalchemy import (
    JSON,
    BigInteger,
    CheckConstraint,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.scope import inherited_scope, scoped_fk, scoped_key


class ModelVersion(Base):
    __tablename__ = "model_versions"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    label_set_id: Mapped[int] = mapped_column(ForeignKey("label_sets.id", ondelete="RESTRICT"))
    dataset_version_id: Mapped[int] = mapped_column(BigInteger)
    version: Mapped[int] = mapped_column(Integer)
    algorithm: Mapped[str] = mapped_column(String(100))
    artifact_uri: Mapped[str] = mapped_column(Text)
    preprocessing_version: Mapped[str] = mapped_column(String(100))
    config: Mapped[dict] = mapped_column(JSON, default=dict)
    metrics: Mapped[dict] = mapped_column(JSON, default=dict)
    status: Mapped[str] = mapped_column(String(20), default="candidate", server_default="candidate")
    __table_args__ = (
        scoped_key("model_versions"),
        scoped_fk("model_versions", "dataset_version_id", "dataset_versions"),
        UniqueConstraint("label_set_id", "version"),
        CheckConstraint("version > 0"),
        CheckConstraint("status IN ('candidate','active','archived')"),
        Index(
            "uq_active_model_per_set",
            "label_set_id",
            unique=True,
            postgresql_where=text("status = 'active'"),
            sqlite_where=text("status = 'active'"),
        ),
    )


class ModelVersionLabel(Base):
    __tablename__ = "model_version_labels"
    label_set_id: Mapped[int] = inherited_scope(ModelVersion, "model_version_id")
    model_version_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    label_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    class_index: Mapped[int] = mapped_column(Integer)
    threshold: Mapped[float] = mapped_column(Float)
    __table_args__ = (
        scoped_fk("model_version_labels", "model_version_id", "model_versions"),
        scoped_fk("model_version_labels", "label_id", "labels"),
        UniqueConstraint("model_version_id", "class_index"),
        CheckConstraint("class_index >= 0"),
        CheckConstraint("threshold >= 0 AND threshold <= 1"),
    )
