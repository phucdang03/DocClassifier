from sqlalchemy import BigInteger, ForeignKey, Index, String, Text, UniqueConstraint, event
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class LabelSet(Base):
    __tablename__ = "label_sets"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    owner_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    name: Mapped[str] = mapped_column(String(100))
    __table_args__ = (
        UniqueConstraint("owner_id", "name", name="uq_owned_set"),
        Index(
            "uq_shared_set",
            "name",
            unique=True,
            postgresql_where=owner_id.is_(None),
            sqlite_where=owner_id.is_(None),
        ),
    )
    description: Mapped[str | None] = mapped_column(Text)


@event.listens_for(LabelSet.__table__, "after_create")
def seed_default(target, connection, **kwargs):
    connection.execute(target.insert().values(id=1, name="Default"))
    if connection.dialect.name == "postgresql":
        connection.exec_driver_sql("SELECT setval(pg_get_serial_sequence('label_sets','id'), 1)")
