"""Separate a personal revision from permission to use a submitted snapshot."""

import sqlalchemy as sa

from alembic import op

revision = "0013"
down_revision = "0012"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "dataset_versions",
        sa.Column("withdrawal_affected", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.create_table(
        "training_contributions",
        sa.Column("document_id", sa.BigInteger(), primary_key=True),
        sa.Column("label_set_id", sa.BigInteger(), primary_key=True),
        sa.Column("revision", sa.Integer(), primary_key=True),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("decision_revision", sa.Integer()),
        sa.Column("withdrawn_at", sa.DateTime(timezone=True)),
        sa.ForeignKeyConstraint(
            ["document_id", "label_set_id", "revision"],
            [
                "annotation_events.document_id",
                "annotation_events.label_set_id",
                "annotation_events.revision",
            ],
            ondelete="CASCADE",
        ),
        sa.CheckConstraint(
            "status IN ('completed','approved','rejected','reopened')",
            name="ck_contribution_status",
        ),
    )
    op.create_index(
        "uq_active_contribution",
        "training_contributions",
        ["document_id", "label_set_id"],
        unique=True,
        postgresql_where=sa.text("withdrawn_at IS NULL AND status IN ('completed','approved')"),
    )
    op.create_index(
        "ix_contribution_queue", "training_contributions", ["label_set_id", "status", "document_id"]
    )
    # Legacy and synthetic items have no provable submission revision.
    op.add_column("dataset_items", sa.Column("submission_revision", sa.Integer()))
    op.create_index(
        "ix_dataset_item_contribution",
        "dataset_items",
        ["document_id", "label_set_id", "submission_revision"],
    )
    op.create_foreign_key(
        "fk_item_contribution",
        "dataset_items",
        "training_contributions",
        ["document_id", "label_set_id", "submission_revision"],
        ["document_id", "label_set_id", "revision"],
        ondelete="RESTRICT",
    )
    # Only 0012 captured explicit authorization. Older or reopened snapshots never go live.
    op.execute("""
        INSERT INTO training_contributions(document_id, label_set_id, revision, status, decision_revision)
        SELECT e.document_id, e.label_set_id, e.revision,
          CASE WHEN a.revision=e.revision AND a.status='completed' THEN 'completed'
               WHEN a.revision=r.revision AND a.status='approved'
                    AND r.action='approved' AND r.status='approved' THEN 'approved'
               WHEN r.action='rejected' THEN 'rejected'
               ELSE 'reopened' END,
          CASE WHEN r.action IN ('approved','rejected') THEN r.revision END
        FROM annotation_events e
        JOIN documents d ON d.id=e.document_id AND d.owner_id=e.actor_id
        JOIN document_annotations a ON a.document_id=e.document_id AND a.label_set_id=e.label_set_id
        LEFT JOIN annotation_events r ON r.document_id=e.document_id AND r.label_set_id=e.label_set_id
             AND r.revision=e.revision+1
        WHERE e.action='submitted' AND e.status='completed' AND e.shared_text_sha256 IS NOT NULL
    """)


def downgrade():
    # Keep revoked snapshots inaccessible even to the older application.
    op.execute("UPDATE dataset_versions SET source_verified=false WHERE withdrawal_affected")
    op.drop_constraint("fk_item_contribution", "dataset_items", type_="foreignkey")
    op.drop_index("ix_dataset_item_contribution", table_name="dataset_items")
    op.drop_column("dataset_items", "submission_revision")
    op.drop_table("training_contributions")
    op.drop_column("dataset_versions", "withdrawal_affected")
