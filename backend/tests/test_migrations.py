import os
# Imports sqlite3 for use in this module.
import sqlite3
# Imports subprocess for use in this module.
import subprocess
# Imports sys for use in this module.
import sys


# Defines the test migration accepts percent encoded database url function; arguments: tmp_path.
def test_migration_accepts_percent_encoded_database_url(tmp_path):
    # Stores tmp_path / 'database%name.sqlite' in database_path.
    database_path = tmp_path / "database%name.sqlite"
    # Stores os.environ.copy() in environment.
    environment = os.environ.copy()
    # Stores 'development' in environment['APP_ENV'].
    environment["APP_ENV"] = "development"
    # Stores f'sqlite:///{database_path.as_posix()}' in environment['DATABASE_URL'].
    environment["DATABASE_URL"] = f"sqlite:///{database_path.as_posix()}"
    # Executes subprocess.run([sys.executable, '-m', 'alembic', 'upgrade', 'head'], cwd=os.path.dirname(os.path.dirname(__file__)), env=environment, check=.
    subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=os.path.dirname(os.path.dirname(__file__)),
        env=environment,
        check=True,
        capture_output=True,
        text=True,
    )
    # Asserts that database_path.exists() is true.
    assert database_path.exists()


# Defines the test initial migration adopts legacy sqlite schema function; arguments: tmp_path.
def test_initial_migration_adopts_legacy_sqlite_schema(tmp_path):
    # Stores tmp_path / 'legacy.sqlite' in database_path.
    database_path = tmp_path / "legacy.sqlite"
    # Stores sqlite3.connect(database_path) in connection.
    connection = sqlite3.connect(database_path)
    # Executes connection.executescript("\n        CREATE TABLE organizations (\n            id VARCHAR(36) PRIMARY KEY,\n            name VARCHAR NOT NULL.
    connection.executescript(
        """
        CREATE TABLE organizations (
            id VARCHAR(36) PRIMARY KEY,
            name VARCHAR NOT NULL,
            created_at DATETIME,
            updated_at DATETIME
        );
        CREATE TABLE users (
            id VARCHAR(36) PRIMARY KEY,
            email VARCHAR NOT NULL,
            role VARCHAR NOT NULL,
            organization_id VARCHAR(36)
        );
        CREATE TABLE bgv_requests (
            id VARCHAR(36) PRIMARY KEY,
            ps_number VARCHAR(50),
            candidate_id VARCHAR(100),
            resource_ps_no VARCHAR(50)
        );
        CREATE TABLE bgv_request_history (
            history_id VARCHAR(36) PRIMARY KEY,
            ps_number VARCHAR(50),
            candidate_id VARCHAR(100),
            resource_ps_no VARCHAR(50),
            created_at INTEGER,
            snapshot_at INTEGER
        );
        INSERT INTO organizations (id, name) VALUES ('org-1', 'Legacy Org');
        INSERT INTO users (id, email, role, organization_id)
            VALUES ('user-1', 'admin@example.com', 'SYSTEM_ADMIN', 'org-1');
        INSERT INTO bgv_requests (id, ps_number, candidate_id, resource_ps_no)
            VALUES ('request-1', '12345', 'candidate-1', 'resource-1');
        """
    )
    # Executes connection.commit().
    connection.commit()
    # Executes connection.close().
    connection.close()

    environment = os.environ.copy()
    environment["APP_ENV"] = "development"
    environment["DATABASE_URL"] = f"sqlite:///{database_path.as_posix()}"
    subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=os.path.dirname(os.path.dirname(__file__)),
        env=environment,
        check=True,
        capture_output=True,
        text=True,
    )

    # Stores sqlite3.connect(database_path) in migrated.
    migrated = sqlite3.connect(database_path)
    # Stores {row[1] for row in migrated.execute("PRAGMA table_info('bgv_requests')")} in columns.
    columns = {
        row[1] for row in migrated.execute("PRAGMA table_info('bgv_requests')")
    }
    # Stores migrated.execute("SELECT users.role, bgv_requests.organization_id FROM users JOIN bgv_requests ON bgv_requests.id = 'req in (user_role, request_org).
    user_role, request_org = migrated.execute(
        "SELECT users.role, bgv_requests.organization_id "
        "FROM users JOIN bgv_requests ON bgv_requests.id = 'request-1' "
        "WHERE users.id = 'user-1'"
    ).fetchone()
    # Asserts that {'organization_id', 'created_by_user_id'}.issubset(columns) is true.
    assert {"organization_id", "created_by_user_id"}.issubset(columns)
    # Asserts that user_role == 'SUPER_ADMIN' is true.
    assert user_role == "SUPER_ADMIN"
    # Asserts that request_org == 'org-1' is true.
    assert request_org == "org-1"
    # Asserts that 'ps_number' in {row[1] for row in migrated.execute("PRAGMA table_info('users')")} is true.
    assert "ps_number" in {row[1] for row in migrated.execute("PRAGMA table_info('users')")}
    # Executes migrated.close().
    migrated.close()
