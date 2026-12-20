# Imports fileConfig from logging.config.
from logging.config import fileConfig

# Imports context from alembic.
from alembic import context
# Imports engine_from_config, pool from sqlalchemy.
from sqlalchemy import engine_from_config, pool
# Imports SQLModel from sqlmodel.
from sqlmodel import SQLModel

# Imports settings from app.config.
from app.config import settings
# Imports models from app.
from app import models  # noqa: F401 - registers all SQLModel tables

# Stores context.config in config.
config = context.config
# ConfigParser treats percent signs as interpolation, including URL-encoded credentials.
# Executes config.set_main_option('sqlalchemy.url', settings.sqlalchemy_database_url.replace('%', '%%')).
config.set_main_option("sqlalchemy.url", settings.sqlalchemy_database_url.replace("%", "%%"))
# Checks the condition config.config_file_name is not None.
if config.config_file_name is not None:
    # Executes fileConfig(config.config_file_name).
    fileConfig(config.config_file_name)

# Stores SQLModel.metadata in target_metadata.
target_metadata = SQLModel.metadata


# Defines the run migrations offline function; arguments: none.
def run_migrations_offline() -> None:
    # Executes context.configure(url=settings.sqlalchemy_database_url, target_metadata=target_metadata, literal_binds=True, dialect_opts={'paramstyle': 'na.
    context.configure(
        url=settings.sqlalchemy_database_url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )
    # Uses the managed context for context.begin_transaction().
    with context.begin_transaction():
        # Executes context.run_migrations().
        context.run_migrations()


# Defines the run migrations online function; arguments: none.
def run_migrations_online() -> None:
    # Stores engine_from_config(config.get_section(config.config_ini_section, {}), prefix='sqlalchemy.', poolclass=pool.NullPool) in connectable.
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    # Uses the managed context for connectable.connect().
    with connectable.connect() as connection:
        # Executes context.configure(connection=connection, target_metadata=target_metadata, compare_type=True).
        context.configure(connection=connection, target_metadata=target_metadata, compare_type=True)
        with context.begin_transaction():
            context.run_migrations()


# Checks the condition context.is_offline_mode().
if context.is_offline_mode():
    # Executes run_migrations_offline().
    run_migrations_offline()
else:
    # Executes run_migrations_online().
    run_migrations_online()
