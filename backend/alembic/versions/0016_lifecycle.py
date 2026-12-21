"""Document trash and restartable purge."""

import sqlalchemy as sa

from alembic import op

revision = "0016"
down_revision = "0015"


def upgrade():
    op.add_column("documents", sa.Column("trashed_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column(
        "documents",
        sa.Column("purge_pending", sa.Boolean(), nullable=False, server_default="false"),
    )


def downgrade():
    if op.get_bind().scalar(
        sa.text(
            "SELECT EXISTS (SELECT 1 FROM documents WHERE trashed_at IS NOT NULL OR purge_pending)"
        )
    ):
        raise RuntimeError("Trash is not empty")
    op.drop_column("documents", "purge_pending")
    op.drop_column("documents", "trashed_at")
