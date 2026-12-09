from logging.config import fileConfig
import os

from alembic import context
from sqlalchemy import engine_from_config, pool
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError

from app.db_base import Base
from app import models  # noqa: F401
from app import metadata_models  # noqa: F401

config = context.config
database_url = os.getenv("MIGRATION_DATABASE_URL")
if not database_url:
    raise RuntimeError(
        "MIGRATION_DATABASE_URL must be configured to run Auth Service migrations."
    )
try:
    parsed_database_url = make_url(database_url)
except ArgumentError:
    raise RuntimeError(
        "MIGRATION_DATABASE_URL must be a valid SQLAlchemy URL."
    ) from None

if (
    parsed_database_url.get_backend_name() != "sqlite"
    and parsed_database_url.username != "datamind_auth_migrator"
):
    raise RuntimeError(
        "MIGRATION_DATABASE_URL must use datamind_auth_migrator."
    )

if parsed_database_url.get_backend_name() != "sqlite":
    expected_database = os.getenv("POSTGRES_DB")
    if not expected_database:
        raise RuntimeError(
            "POSTGRES_DB must be configured for PostgreSQL migrations."
        )
    if parsed_database_url.database != expected_database:
        raise RuntimeError(
            "MIGRATION_DATABASE_URL database must match POSTGRES_DB exactly."
        )

config.set_main_option(
    "sqlalchemy.url", database_url.replace("%", "%%")
)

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
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
