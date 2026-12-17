"""Ràng buộc cùng bộ nhãn từ dataset đến từng đầu ra của model."""

from sqlalchemy import BigInteger, ForeignKeyConstraint, UniqueConstraint, select
from sqlalchemy.orm import mapped_column


def scoped_key(table: str):
    return UniqueConstraint("id", "label_set_id", name=f"uq_{table}_scope")


def scoped_fk(child: str, column: str, parent: str):
    return ForeignKeyConstraint(
        [column, "label_set_id"],
        [f"{parent}.id", f"{parent}.label_set_id"],
        name=f"fk_{child}_{column}_scope",
        ondelete="RESTRICT",
    )


def inherited_scope(parent, column: str):
    """Hỗ trợ lệnh ORM cũ. Khi ghi theo lô nên cung cấp label_set_id để bỏ qua SELECT."""

    def default(context):
        parent_id = context.get_current_parameters()[column]
        return context.connection.scalar(select(parent.label_set_id).where(parent.id == parent_id))

    return mapped_column(BigInteger, default=default, nullable=False)
