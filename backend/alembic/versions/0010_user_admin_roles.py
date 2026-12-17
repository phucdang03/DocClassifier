"""Retire reviewer without granting any new privileges."""

from alembic import op

revision = "0010"
down_revision = "0009"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("UPDATE users SET role = 'user' WHERE role = 'reviewer'")
    op.create_check_constraint("ck_users_role", "users", "role IN ('user','admin')")


def downgrade():
    # Never automatically grant privileges to accounts after a downgrade.
    op.drop_constraint("ck_users_role", "users", type_="check")
