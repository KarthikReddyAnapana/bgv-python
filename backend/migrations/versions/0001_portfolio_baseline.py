"""Create/update the portfolio schema, including upgrades from the original SQLite app.

Revision ID: 0001_portfolio_baseline
Revises:
"""
from datetime import datetime, timezone
from uuid import uuid4

# Imports op from alembic.
from alembic import op
# Imports sqlalchemy for use in this module.
import sqlalchemy as sa
# Imports inspect, text from sqlalchemy.
from sqlalchemy import inspect, text
from sqlmodel import SQLModel

from app import models  # noqa: F401 - registers all SQLModel tables

# Stores '0001_portfolio_baseline' in revision.
revision = "0001_portfolio_baseline"
# Stores None in down_revision.
down_revision = None
# Stores None in branch_labels.
branch_labels = None
# Stores None in depends_on.
depends_on = None


# Defines the ensure column function; arguments: connection, table_name, column.
def _ensure_column(connection, table_name, column):
    # Stores {column_info['name'] for column_info in inspect(connection).get_columns(table_name)} in existing.
    existing = {column_info["name"] for column_info in inspect(connection).get_columns(table_name)}
    # Checks the condition column.name not in existing.
    if column.name not in existing:
        # Executes op.add_column(table_name, column).
        op.add_column(table_name, column)


# Defines the ensure index function; arguments: connection, name, table, column, unique.
def _ensure_index(connection, name, table, column, unique=False):
    # Stores {index['name'] for index in inspect(connection).get_indexes(table)} in existing.
    existing = {index["name"] for index in inspect(connection).get_indexes(table)}
    # Checks the condition name not in existing.
    if name not in existing:
        # Executes op.create_index(name, table, [column], unique=unique, **{'sqlite_where': text(f'{column} IS NOT NULL'), 'postgresql_where': text(f'{column} .
        op.create_index(
            name,
            table,
            [column],
            unique=unique,
            **(
                {
                    "sqlite_where": text(f"{column} IS NOT NULL"),
                    "postgresql_where": text(f"{column} IS NOT NULL"),
                }
                if unique
                else {}
            ),
        )


# Defines the upgrade function; arguments: none.
def upgrade():
    # Stores op.get_bind() in connection.
    connection = op.get_bind()
    # create_all creates missing tables; explicit additions below also upgrade legacy SQLite tables.
    # Executes SQLModel.metadata.create_all(bind=connection).
    SQLModel.metadata.create_all(bind=connection)

    # Stores {'users': [sa.Column('ps_number', sa.String(length=50), nullable=True)], 'bgv_requests': [sa.Column('organization_id', s in additions.
    additions = {
        "users": [sa.Column("ps_number", sa.String(length=50), nullable=True)],
        "bgv_requests": [
            sa.Column("organization_id", sa.String(length=36), nullable=True),
            sa.Column("created_by_user_id", sa.String(length=36), nullable=True),
        ],
        "bgv_request_history": [
            sa.Column("organization_id", sa.String(length=36), nullable=True),
            sa.Column("actor_user_id", sa.String(length=36), nullable=True),
            sa.Column("interim_date", sa.String(length=10), nullable=True),
            sa.Column("interim_status", sa.String(length=100), nullable=True),
            sa.Column("final_bgv_date", sa.String(length=10), nullable=True),
            sa.Column("final_bgv_status", sa.String(length=100), nullable=True),
        ],
    }
    # Iterates over additions.items() and assigns each item to (table_name, columns).
    for table_name, columns in additions.items():
        # Iterates over columns and assigns each item to column.
        for column in columns:
            # Executes _ensure_column(connection, table_name, column).
            _ensure_column(connection, table_name, column)

    # Stores connection.execute(text('SELECT id FROM organizations LIMIT 1')).scalar() in org_id.
    org_id = connection.execute(text("SELECT id FROM organizations LIMIT 1")).scalar()
    # Checks the condition org_id is None.
    if org_id is None:
        # Stores str(uuid4()) in org_id.
        org_id = str(uuid4())
        now = datetime.now(timezone.utc)
        # Executes connection.execute(text('INSERT INTO organizations (id, name, created_at, updated_at) VALUES (:id, :name, :created_at, :updated_at)'), {'id'.
        connection.execute(
            text(
                "INSERT INTO organizations (id, name, created_at, updated_at) "
                "VALUES (:id, :name, :created_at, :updated_at)"
            ),
            {
                "id": org_id,
                "name": "Default Organization",
                "created_at": now,
                "updated_at": now,
            },
        )

    # Executes connection.execute(text('UPDATE bgv_requests SET organization_id = :org_id WHERE organization_id IS NULL'), {'org_id': org_id}).
    connection.execute(
        text("UPDATE bgv_requests SET organization_id = :org_id WHERE organization_id IS NULL"),
        {"org_id": org_id},
    )
    # Executes connection.execute(text('UPDATE bgv_request_history SET organization_id = :org_id WHERE organization_id IS NULL'), {'org_id': org_id}).
    connection.execute(
        text("UPDATE bgv_request_history SET organization_id = :org_id WHERE organization_id IS NULL"),
        {"org_id": org_id},
    )
    # Executes connection.execute(text('UPDATE users SET organization_id = :org_id WHERE organization_id IS NULL'), {'org_id': org_id}).
    connection.execute(
        text("UPDATE users SET organization_id = :org_id WHERE organization_id IS NULL"),
        {"org_id": org_id},
    )
    # Executes connection.execute(text("UPDATE users SET role = 'SUPER_ADMIN' WHERE role = 'SYSTEM_ADMIN'")).
    connection.execute(text("UPDATE users SET role = 'SUPER_ADMIN' WHERE role = 'SYSTEM_ADMIN'"))
    # Executes connection.execute(text("UPDATE users SET role = 'PM' WHERE role = 'CLIENT_USER'")).
    connection.execute(text("UPDATE users SET role = 'PM' WHERE role = 'CLIENT_USER'"))

    # Executes _ensure_index(connection, 'ix_users_email', 'users', 'email').
    _ensure_index(connection, "ix_users_email", "users", "email")
    # Executes _ensure_index(connection, 'ix_bgv_requests_organization_id', 'bgv_requests', 'organization_id').
    _ensure_index(connection, "ix_bgv_requests_organization_id", "bgv_requests", "organization_id")
    # Executes _ensure_index(connection, 'uq_bgv_requests_candidate_id', 'bgv_requests', 'candidate_id', unique=True).
    _ensure_index(connection, "uq_bgv_requests_candidate_id", "bgv_requests", "candidate_id", unique=True)
    # Executes _ensure_index(connection, 'uq_bgv_requests_resource_ps_no', 'bgv_requests', 'resource_ps_no', unique=True).
    _ensure_index(connection, "uq_bgv_requests_resource_ps_no", "bgv_requests", "resource_ps_no", unique=True)
    # Executes _ensure_index(connection, 'uq_users_ps_number', 'users', 'ps_number', unique=True).
    _ensure_index(connection, "uq_users_ps_number", "users", "ps_number", unique=True)


# Defines the downgrade function; arguments: none.
def downgrade():
    # This baseline also adopts legacy SQLite databases; dropping all domain tables is unsafe.
    # Raises NotImplementedError('The schema-adoption baseline cannot be safely downgraded').
    raise NotImplementedError("The schema-adoption baseline cannot be safely downgraded")
