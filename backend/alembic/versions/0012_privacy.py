"""No implicit permission for historical submissions or dataset snapshots."""

import sqlalchemy as sa

from alembic import op

revision = "0012"
down_revision = "0011"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("annotation_events", sa.Column("shared_text_sha256", sa.String(64)))
    op.add_column(
        "dataset_versions",
        sa.Column("source_verified", sa.Boolean(), nullable=False, server_default=sa.false()),
    )


def downgrade():
    op.drop_column("dataset_versions", "source_verified")
    op.drop_column("annotation_events", "shared_text_sha256")
