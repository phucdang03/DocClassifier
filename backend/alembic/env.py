from logging.config import fileConfig

from sqlalchemy import engine_from_config, inspect, pool

from alembic import context
from app import models  # noqa: F401  (đăng ký mọi model vào metadata)
from app.core.config import settings
from app.core.database import Base

config = context.config
config.set_main_option("sqlalchemy.url", settings.database_url.replace("%", "%%"))

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    context.configure(
        url=config.get_main_option("sqlalchemy.url"),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def check_lineage(connection):
    # Cloud 0007 used the same revision ID for an incompatible personal-label schema.
    if "0007" not in context.get_context().get_current_heads():
        return
    schema = inspect(connection)
    if (
        not schema.has_table("deployment_events")
        or not schema.has_table("document_annotations")
        or not {"completed_by", "reviewed_by", "review_note"}
        <= {col["name"] for col in schema.get_columns("document_annotations")}
        or not {"active_id", "previous_id", "revision", "label_set_id"}
        <= {col["name"] for col in schema.get_columns("deployment_events")}
    ):
        raise RuntimeError("Incompatible 0007 schema (Cloud). Stop and migrate a copy separately.")


def run_migrations_online() -> None:
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
        )
        with context.begin_transaction():
            check_lineage(connection)
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
