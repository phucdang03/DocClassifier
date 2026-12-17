from datetime import datetime

from sqlalchemy import BigInteger, CheckConstraint, DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.scope import scoped_fk


class DeploymentEvent(Base):
    __tablename__ = "deployment_events"
    label_set_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    revision: Mapped[int] = mapped_column(primary_key=True)
    previous_id: Mapped[int | None] = mapped_column(BigInteger)
    active_id: Mapped[int | None] = mapped_column(BigInteger)
    actor_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    action: Mapped[str] = mapped_column(String(16))
    note: Mapped[str] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    __table_args__ = (
        scoped_fk("deployment_events", "previous_id", "model_versions"),
        scoped_fk("deployment_events", "active_id", "model_versions"),
        CheckConstraint("revision > 0"),
        CheckConstraint(
            "(action = 'deactivate' AND previous_id IS NOT NULL AND active_id IS NULL) OR (action IN ('activate','rollback') AND active_id IS NOT NULL)"
        ),
    )
