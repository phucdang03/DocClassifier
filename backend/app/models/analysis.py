from datetime import date

from sqlalchemy import JSON, BigInteger, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class AnalysisCall(Base):
    """A consumed consent token and cost reservation, independent of document lifetime."""

    __tablename__ = "analysis_calls"
    token: Mapped[str] = mapped_column(String(64), primary_key=True)
    day: Mapped[date] = mapped_column(index=True)
    micro_usd: Mapped[int]
    outcome: Mapped[str] = mapped_column(String(32))


class SavedAnalysis(Base):
    __tablename__ = "saved_analyses"
    document_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("documents.id", ondelete="CASCADE"), primary_key=True
    )
    result: Mapped[dict] = mapped_column(JSON)
