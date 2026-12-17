from sqlalchemy import BigInteger, String, Text, event
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class LabelSet(Base):
    __tablename__ = "label_sets"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True)
    description: Mapped[str | None] = mapped_column(Text)


@event.listens_for(LabelSet.__table__, "after_create")
def seed_default(target, connection, **kwargs):
    connection.execute(target.insert().values(id=1, name="Default"))
    if connection.dialect.name == "postgresql":
        connection.exec_driver_sql("SELECT setval(pg_get_serial_sequence('label_sets','id'), 1)")
