"""Opt-in analysis, durable daily reservations and reviewed fields."""

import sqlalchemy as sa

from alembic import op

revision = "0018"
down_revision = "0017"


def upgrade():
    op.create_table(
        "analysis_calls",
        sa.Column("token", sa.String(64), primary_key=True),
        sa.Column("day", sa.Date(), nullable=False),
        sa.Column("micro_usd", sa.Integer(), nullable=False),
        sa.Column("outcome", sa.String(32), nullable=False),
    )
    op.create_index("ix_analysis_calls_day", "analysis_calls", ["day"])
    op.create_table(
        "saved_analyses",
        sa.Column(
            "document_id",
            sa.BigInteger(),
            sa.ForeignKey("documents.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("result", sa.JSON(), nullable=False),
    )


def downgrade():
    if op.get_bind().scalar(
        sa.text(
            "SELECT EXISTS (SELECT 1 FROM analysis_calls) OR EXISTS (SELECT 1 FROM saved_analyses)"
        )
    ):
        raise RuntimeError("Analysis records exist. Back up and review before downgrade.")
    op.drop_table("saved_analyses")
    op.drop_table("analysis_calls")
