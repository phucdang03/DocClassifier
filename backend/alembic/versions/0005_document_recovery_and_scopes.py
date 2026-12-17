"""Track extraction ownership and enforce consistent label sets across ML tables."""

import sqlalchemy as sa

from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None

# Parent rows need an explicit composite unique key even though id is unique.
PARENTS = ("datasets", "dataset_versions", "dataset_items", "labels", "model_versions")
INHERIT = (
    ("dataset_versions", "dataset_id", "datasets"),
    ("dataset_items", "dataset_version_id", "dataset_versions"),
    ("dataset_item_labels", "item_id", "dataset_items"),
    ("model_version_labels", "model_version_id", "model_versions"),
)
LINKS = INHERIT + (
    ("dataset_item_labels", "label_id", "labels"),
    ("model_versions", "dataset_version_id", "dataset_versions"),
    ("model_version_labels", "label_id", "labels"),
)


def upgrade():
    op.add_column("documents", sa.Column("extraction_started_at", sa.DateTime(timezone=True)))
    op.add_column("documents", sa.Column("extraction_token", sa.String(32)))
    for child, key, parent in INHERIT:
        op.add_column(child, sa.Column("label_set_id", sa.BigInteger()))
        op.execute(
            f"UPDATE {child} AS c SET label_set_id=p.label_set_id FROM {parent} AS p WHERE c.{key}=p.id"
        )
        op.alter_column(child, "label_set_id", nullable=False)

    for table in PARENTS:
        op.create_unique_constraint(f"uq_{table}_scope", table, ["id", "label_set_id"])
    for child, key, parent in LINKS:
        # ADD CONSTRAINT validates old rows too. Any mismatch aborts the transaction.
        op.create_foreign_key(
            f"fk_{child}_{key}_scope",
            child,
            parent,
            [key, "label_set_id"],
            ["id", "label_set_id"],
            ondelete="RESTRICT",
        )
        op.drop_constraint(f"{child}_{key}_fkey", child, type_="foreignkey")


def downgrade():
    for child, key, parent in reversed(LINKS):
        op.create_foreign_key(
            f"{child}_{key}_fkey", child, parent, [key], ["id"], ondelete="RESTRICT"
        )
        op.drop_constraint(f"fk_{child}_{key}_scope", child, type_="foreignkey")
    for table in reversed(PARENTS):
        op.drop_constraint(f"uq_{table}_scope", table, type_="unique")
    for child, _, _ in reversed(INHERIT):
        op.drop_column(child, "label_set_id")
    op.drop_column("documents", "extraction_token")
    op.drop_column("documents", "extraction_started_at")
