"""Derived data. Never keep an extra copy of the source text."""

from hashlib import sha256

from sqlalchemy import JSON, REAL, BigInteger, ForeignKey, Index, String, delete, event, inspect
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.document import DocumentContent


class Chunk(Base):
    __tablename__ = "document_chunks"
    __table_args__ = (Index("ix_chunks_scope", "owner_id", "model_version", "document_id"),)
    document_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("documents.id", ondelete="CASCADE"), primary_key=True
    )
    position: Mapped[int] = mapped_column(primary_key=True)
    owner_id: Mapped[int] = mapped_column(BigInteger)
    text_revision: Mapped[str] = mapped_column(String(64))
    model_version: Mapped[str] = mapped_column(String(96))
    start_char: Mapped[int]
    end_char: Mapped[int]
    page: Mapped[int | None]
    final: Mapped[bool]
    embedding: Mapped[list[float]] = mapped_column(ARRAY(REAL).with_variant(JSON, "sqlite"))


@event.listens_for(DocumentContent, "before_update")
def invalidate(_mapper, connection, content):
    if inspect(content).attrs.text.history.has_changes():
        connection.execute(delete(Chunk).where(Chunk.document_id == content.document_id))
        content.meta = {**content.meta, "text_revision": sha256(content.text.encode()).hexdigest()}
