"""Per-set annotation workflow, label provenance and history."""

import sqlalchemy as sa

from alembic import op

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None


def user_id(name):
    return sa.Column(name, sa.BigInteger(), sa.ForeignKey("users.id", ondelete="SET NULL"))


def upgrade():
    op.add_column(
        "document_labels",
        sa.Column("source", sa.String(16), nullable=False, server_default="legacy"),
    )
    op.create_check_constraint(
        "ck_document_label_source", "document_labels", "source IN ('manual','imported','legacy')"
    )
    op.create_table(
        "document_annotations",
        sa.Column(
            "document_id",
            sa.BigInteger(),
            sa.ForeignKey("documents.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column(
            "label_set_id",
            sa.BigInteger(),
            sa.ForeignKey("label_sets.id", ondelete="RESTRICT"),
            primary_key=True,
        ),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False),
        user_id("annotated_by"),
        user_id("completed_by"),
        sa.Column("completed_at", sa.DateTime(timezone=True)),
        user_id("reviewed_by"),
        sa.Column("reviewed_at", sa.DateTime(timezone=True)),
        sa.Column("review_note", sa.Text()),
        sa.Column("confirmed_empty", sa.Boolean(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "status IN ('in_progress','completed','approved','rejected')",
            name="ck_annotation_status",
        ),
        sa.CheckConstraint("revision > 0", name="ck_annotation_revision"),
        sa.CheckConstraint(
            "(status = 'in_progress' AND completed_at IS NULL AND reviewed_at IS NULL) OR (status = 'completed' AND completed_at IS NOT NULL AND reviewed_at IS NULL) OR (status IN ('approved','rejected') AND completed_at IS NOT NULL AND reviewed_at IS NOT NULL)",
            name="ck_annotation_times",
        ),
        sa.CheckConstraint(
            "status <> 'rejected' OR (review_note IS NOT NULL AND length(trim(review_note)) > 0)",
            name="ck_rejection_reason",
        ),
        sa.CheckConstraint(
            "reviewed_by IS NULL OR (reviewed_by <> completed_by AND reviewed_by <> annotated_by)",
            name="ck_no_self_review",
        ),
    )
    op.create_index(
        "ix_annotation_queue", "document_annotations", ["label_set_id", "status", "document_id"]
    )
    op.create_table(
        "annotation_events",
        sa.Column("document_id", sa.BigInteger(), primary_key=True),
        sa.Column("label_set_id", sa.BigInteger(), primary_key=True),
        sa.Column("revision", sa.Integer(), primary_key=True),
        sa.Column("action", sa.String(30), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        user_id("actor_id"),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("note", sa.Text()),
        sa.Column("labels", sa.JSON(), nullable=False),
        sa.Column("confirmed_empty", sa.Boolean(), nullable=False),
        sa.ForeignKeyConstraint(
            ["document_id", "label_set_id"],
            ["document_annotations.document_id", "document_annotations.label_set_id"],
            ondelete="CASCADE",
        ),
    )
    # A missing user ID alone is not proof of import (ON DELETE SET NULL).
    op.execute("UPDATE document_labels SET source='manual' WHERE labeled_by IS NOT NULL")
    op.execute("""UPDATE document_labels dl SET source='imported' FROM document_contents dc
                  WHERE dl.document_id=dc.document_id AND dl.labeled_by IS NULL
                  AND dc.metadata->>'source'='cmu_movie_summary_corpus'""")
    op.execute("""INSERT INTO document_annotations
       (document_id,label_set_id,status,revision,annotated_by,updated_at,confirmed_empty)
       SELECT DISTINCT ON (dl.document_id,l.label_set_id) dl.document_id,l.label_set_id,
              'in_progress',1,dl.labeled_by,dl.labeled_at,false
       FROM document_labels dl JOIN labels l ON dl.label_id=l.id
       ORDER BY dl.document_id,l.label_set_id,dl.labeled_at DESC,dl.label_id DESC""")
    op.execute("""INSERT INTO annotation_events
       (document_id,label_set_id,revision,action,status,occurred_at,labels,confirmed_empty)
       SELECT dl.document_id,l.label_set_id,1,'migrated','in_progress',now(),
              json_agg(json_build_object('label_id',l.id,'name',l.name,'source',dl.source,
                 'labeled_by',dl.labeled_by) ORDER BY l.id),false
       FROM document_labels dl JOIN labels l ON l.id=dl.label_id
       GROUP BY dl.document_id,l.label_set_id""")


def downgrade():
    op.drop_table("annotation_events")
    op.drop_table("document_annotations")
    op.drop_constraint("ck_document_label_source", "document_labels", type_="check")
    op.drop_column("document_labels", "source")
