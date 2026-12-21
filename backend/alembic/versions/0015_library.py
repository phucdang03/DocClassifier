"""Personal document folders and favorites."""

import sqlalchemy as sa

from alembic import op

revision = "0015"
down_revision = "0014"


def upgrade():
    op.add_column("documents", sa.Column("folder", sa.String(100), nullable=True))
    op.add_column(
        "documents", sa.Column("favorite", sa.Boolean(), nullable=False, server_default="false")
    )


def downgrade():
    if op.get_bind().scalar(
        sa.text("SELECT EXISTS (SELECT 1 FROM documents WHERE folder IS NOT NULL OR favorite)")
    ):
        raise RuntimeError("Library metadata exists")
    op.drop_column("documents", "favorite")
    op.drop_column("documents", "folder")
