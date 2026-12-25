"""Rebuildable local search index. Keep pgvector optional for keyword-only deployments."""

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import ARRAY

from alembic import op

revision = "0019"
down_revision = "0018"


def upgrade():
    op.create_table(
        "document_chunks",
        sa.Column(
            "document_id",
            sa.BigInteger(),
            sa.ForeignKey("documents.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("position", sa.Integer(), primary_key=True),
        sa.Column("owner_id", sa.BigInteger(), nullable=False),
        sa.Column("text_revision", sa.String(64), nullable=False),
        sa.Column("model_version", sa.String(96), nullable=False),
        sa.Column("start_char", sa.Integer(), nullable=False),
        sa.Column("end_char", sa.Integer(), nullable=False),
        sa.Column("page", sa.Integer()),
        sa.Column("final", sa.Boolean(), nullable=False),
        sa.Column("embedding", ARRAY(sa.REAL()), nullable=False),
    )
    op.create_index(
        "ix_chunks_scope", "document_chunks", ["owner_id", "model_version", "document_id"]
    )


def downgrade():
    op.drop_table("document_chunks")
