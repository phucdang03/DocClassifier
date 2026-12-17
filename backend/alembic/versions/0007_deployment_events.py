"""Deployment history per label set."""

import sqlalchemy as sa

from alembic import op

revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "deployment_events",
        sa.Column("label_set_id", sa.BigInteger(), primary_key=True),
        sa.Column("revision", sa.Integer(), primary_key=True),
        sa.Column("previous_id", sa.BigInteger()),
        sa.Column("active_id", sa.BigInteger()),
        sa.Column("actor_id", sa.BigInteger(), sa.ForeignKey("users.id", ondelete="SET NULL")),
        sa.Column("action", sa.String(16), nullable=False),
        sa.Column("note", sa.String(500), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.CheckConstraint("revision > 0"),
        sa.CheckConstraint(
            "(action = 'deactivate' AND previous_id IS NOT NULL AND active_id IS NULL) OR (action IN ('activate','rollback') AND active_id IS NOT NULL)"
        ),
        *[
            sa.ForeignKeyConstraint(
                [key, "label_set_id"],
                ["model_versions.id", "model_versions.label_set_id"],
                ondelete="RESTRICT",
                name=f"fk_deployment_events_{key}_scope",
            )
            for key in ("previous_id", "active_id")
        ],
    )


def downgrade():
    op.drop_table("deployment_events")
