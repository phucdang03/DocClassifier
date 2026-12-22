"""Bounded durable extraction and training."""

import sqlalchemy as sa

from alembic import op

revision = "0017"
down_revision = "0016"


def upgrade():
    op.add_column("documents", sa.Column("extraction_attempts", sa.Integer()))
    op.create_table(
        "training_jobs",
        sa.Column("id", sa.BigInteger(), primary_key=True),
        sa.Column("key", sa.String(64), nullable=False, unique=True),
        sa.Column(
            "owner_id",
            sa.BigInteger(),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("kind", sa.String(16), nullable=False),
        sa.Column("source_id", sa.BigInteger(), nullable=False),
        sa.Column("config", sa.JSON(), nullable=False),
        sa.Column("state", sa.String(16), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False),
        sa.Column("started", sa.BigInteger()),
        sa.Column("token", sa.String(32)),
        sa.Column("model_id", sa.BigInteger()),
        sa.Column("error", sa.String(500)),
    )


def downgrade():
    if op.get_bind().scalar(
        sa.text(
            "SELECT EXISTS(SELECT 1 FROM training_jobs) OR EXISTS(SELECT 1 FROM documents WHERE extraction_attempts IS NOT NULL AND status IN ('uploaded','extracting'))"
        )
    ):
        raise RuntimeError("Job history or pending work exists")
    op.drop_table("training_jobs")
    op.drop_column("documents", "extraction_attempts")
