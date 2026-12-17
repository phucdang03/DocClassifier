"""Link submitted annotations to model predictions."""

import sqlalchemy as sa

from alembic import op

revision = "0009"
down_revision = "0008"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("annotation_events", sa.Column("prediction_id", sa.BigInteger(), nullable=True))
    op.create_foreign_key(
        "fk_event_prediction",
        "annotation_events",
        "predictions",
        ["prediction_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index("ix_annotation_events_prediction_id", "annotation_events", ["prediction_id"])


def downgrade():
    op.drop_index("ix_annotation_events_prediction_id", table_name="annotation_events")
    op.drop_constraint("fk_event_prediction", "annotation_events", type_="foreignkey")
    op.drop_column("annotation_events", "prediction_id")
