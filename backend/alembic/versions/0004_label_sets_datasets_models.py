"""Introduce label sets and versioned ML metadata without deleting existing labels."""

import sqlalchemy as sa

from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "label_sets",
        sa.Column("id", sa.BigInteger(), primary_key=True),
        sa.Column("name", sa.String(100), nullable=False, unique=True),
        sa.Column("description", sa.Text()),
    )
    op.execute("INSERT INTO label_sets (id,name) VALUES (1,'Default')")
    op.execute("SELECT setval(pg_get_serial_sequence('label_sets','id'),1)")
    op.add_column(
        "labels", sa.Column("label_set_id", sa.BigInteger(), nullable=False, server_default="1")
    )
    op.create_foreign_key(
        "fk_labels_label_set", "labels", "label_sets", ["label_set_id"], ["id"], ondelete="RESTRICT"
    )
    op.drop_constraint("labels_name_key", "labels", type_="unique")
    op.create_index(
        "uq_labels_set_name_ci", "labels", ["label_set_id", sa.text("lower(name)")], unique=True
    )
    op.create_check_constraint("ck_labels_threshold", "labels", "threshold >= 0 AND threshold <= 1")
    op.create_table(
        "datasets",
        sa.Column("id", sa.BigInteger(), primary_key=True),
        sa.Column(
            "label_set_id",
            sa.BigInteger(),
            sa.ForeignKey("label_sets.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("name", sa.String(100), nullable=False),
        sa.UniqueConstraint("label_set_id", "name"),
    )
    op.create_table(
        "dataset_versions",
        sa.Column("id", sa.BigInteger(), primary_key=True),
        sa.Column(
            "dataset_id",
            sa.BigInteger(),
            sa.ForeignKey("datasets.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="draft"),
        sa.UniqueConstraint("dataset_id", "version"),
        sa.CheckConstraint("status IN ('draft','frozen')"),
        sa.CheckConstraint("version > 0"),
    )
    op.create_table(
        "dataset_items",
        sa.Column("id", sa.BigInteger(), primary_key=True),
        sa.Column(
            "dataset_version_id",
            sa.BigInteger(),
            sa.ForeignKey("dataset_versions.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "document_id",
            sa.BigInteger(),
            sa.ForeignKey("documents.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("text_snapshot", sa.Text(), nullable=False),
        sa.Column("split", sa.String(20), nullable=False),
        sa.UniqueConstraint("dataset_version_id", "document_id"),
        sa.CheckConstraint("split IN ('train','validation','test')"),
    )
    op.create_table(
        "dataset_item_labels",
        sa.Column(
            "item_id",
            sa.BigInteger(),
            sa.ForeignKey("dataset_items.id", ondelete="RESTRICT"),
            primary_key=True,
        ),
        sa.Column(
            "label_id",
            sa.BigInteger(),
            sa.ForeignKey("labels.id", ondelete="RESTRICT"),
            primary_key=True,
        ),
        sa.Column("name_snapshot", sa.String(100), nullable=False),
    )
    op.create_table(
        "model_versions",
        sa.Column("id", sa.BigInteger(), primary_key=True),
        sa.Column(
            "label_set_id",
            sa.BigInteger(),
            sa.ForeignKey("label_sets.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "dataset_version_id",
            sa.BigInteger(),
            sa.ForeignKey("dataset_versions.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("algorithm", sa.String(100), nullable=False),
        sa.Column("artifact_uri", sa.Text(), nullable=False),
        sa.Column("preprocessing_version", sa.String(100), nullable=False),
        sa.Column("config", sa.JSON(), nullable=False),
        sa.Column("metrics", sa.JSON(), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="candidate"),
        sa.UniqueConstraint("label_set_id", "version"),
        sa.CheckConstraint("version > 0"),
        sa.CheckConstraint("status IN ('candidate','active','archived')"),
    )
    op.create_index(
        "uq_active_model_per_set",
        "model_versions",
        ["label_set_id"],
        unique=True,
        postgresql_where=sa.text("status = 'active'"),
    )
    op.create_table(
        "model_version_labels",
        sa.Column(
            "model_version_id",
            sa.BigInteger(),
            sa.ForeignKey("model_versions.id", ondelete="RESTRICT"),
            primary_key=True,
        ),
        sa.Column(
            "label_id",
            sa.BigInteger(),
            sa.ForeignKey("labels.id", ondelete="RESTRICT"),
            primary_key=True,
        ),
        sa.Column("class_index", sa.Integer(), nullable=False),
        sa.Column("threshold", sa.Float(), nullable=False),
        sa.UniqueConstraint("model_version_id", "class_index"),
        sa.CheckConstraint("class_index >= 0"),
        sa.CheckConstraint("threshold >= 0 AND threshold <= 1"),
    )


def downgrade():
    raise RuntimeError("Unsafe downgrade: restore the pre-0004 database backup instead.")
