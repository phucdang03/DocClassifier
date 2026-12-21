"""Keep existing sets shared. Allow independent private namespaces."""

import sqlalchemy as sa

from alembic import op

revision = "0014"
down_revision = "0013"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "label_sets",
        sa.Column("owner_id", sa.BigInteger(), sa.ForeignKey("users.id", ondelete="RESTRICT")),
    )
    op.drop_constraint("label_sets_name_key", "label_sets", type_="unique")
    op.create_index(
        "uq_shared_set",
        "label_sets",
        ["name"],
        unique=True,
        postgresql_where=sa.text("owner_id IS NULL"),
    )
    op.create_unique_constraint("uq_owned_set", "label_sets", ["owner_id", "name"])


def downgrade():
    if op.get_bind().scalar(
        sa.text("SELECT EXISTS(SELECT 1 FROM label_sets WHERE owner_id IS NOT NULL)")
    ):
        raise RuntimeError(
            "Private sets exist. Restore a verified backup instead of exposing them."
        )
    op.drop_constraint("uq_owned_set", "label_sets", type_="unique")
    op.drop_index("uq_shared_set", table_name="label_sets")
    op.create_unique_constraint("label_sets_name_key", "label_sets", ["name"])
    op.drop_column("label_sets", "owner_id")
