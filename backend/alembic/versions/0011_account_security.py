"""Account lifecycle, revocable sessions and security history."""

import sqlalchemy as sa

from alembic import op

revision = "0011"
down_revision = "0010"
branch_labels = depends_on = None


def upgrade():
    for name in ("locked", "recovery_requested"):
        op.add_column(
            "users", sa.Column(name, sa.Boolean(), nullable=False, server_default=sa.false())
        )
    for name in ("auth_version", "failures", "failed_since", "reset_until"):
        op.add_column("users", sa.Column(name, sa.Integer(), nullable=False, server_default="0"))
    op.add_column("users", sa.Column("reset_digest", sa.String(64), unique=True))
    op.create_table(
        "login_sessions",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column(
            "user_id",
            sa.BigInteger(),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        sa.Column("digest", sa.String(64), nullable=False),
        sa.Column("expires", sa.BigInteger(), nullable=False),
    )
    op.create_table(
        "security_events",
        sa.Column("id", sa.BigInteger(), primary_key=True),
        sa.Column("action", sa.String(64), nullable=False),
        sa.Column("actor_id", sa.BigInteger()),
        sa.Column("target_id", sa.BigInteger()),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    )


def downgrade():
    op.drop_table("security_events")
    op.drop_table("login_sessions")
    for name in (
        "reset_digest",
        "reset_until",
        "failed_since",
        "failures",
        "auth_version",
        "locked",
        "recovery_requested",
    ):
        op.drop_column("users", name)
