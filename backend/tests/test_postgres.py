import os
import subprocess
import sys
# Imports textwrap for use in this module.
import textwrap
# Imports Path from pathlib.
from pathlib import Path

# Imports pytest for use in this module.
import pytest


@pytest.mark.skipif(
    not os.environ.get("PG_TEST_DATABASE_URL"),
    reason="Set PG_TEST_DATABASE_URL to an empty, disposable PostgreSQL database",
)
# Defines the test postgres migration bootstrap and account provisioning function; arguments: none.
def test_postgres_migration_bootstrap_and_account_provisioning():
    environment = os.environ.copy()
    # Executes environment.update(APP_ENV='production', DATABASE_URL=environment['PG_TEST_DATABASE_URL'], JWT_SECRET='integration-test-secret-not-for-produ.
    environment.update(
        APP_ENV="production",
        DATABASE_URL=environment["PG_TEST_DATABASE_URL"],
        JWT_SECRET="integration-test-secret-not-for-production-use",
        BOOTSTRAP_ADMIN_EMAIL="bootstrap@example.com",
        BOOTSTRAP_ADMIN_PASSWORD="IntegrationPassword123!",
    )
    # Stores Path(__file__).resolve().parents[1] in backend_dir.
    backend_dir = Path(__file__).resolve().parents[1]
    # Stores textwrap.dedent('\n        from sqlalchemy import create_engine, inspect\n        from app.config import settings\n\n    in script.
    script = textwrap.dedent(
        """
        from sqlalchemy import create_engine, inspect
        from app.config import settings

        assert settings.sqlalchemy_database_url.startswith("postgresql+psycopg://")
        engine = create_engine(settings.sqlalchemy_database_url)
        assert not inspect(engine).get_table_names(), "PG_TEST_DATABASE_URL must point to an empty test database"
        engine.dispose()
        """
    )
    # Executes subprocess.run([sys.executable, '-c', script], cwd=backend_dir, env=environment, check=True).
    subprocess.run([sys.executable, "-c", script], cwd=backend_dir, env=environment, check=True)
    # Executes subprocess.run([sys.executable, '-m', 'alembic', 'upgrade', 'head'], cwd=backend_dir, env=environment, check=True).
    subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=backend_dir,
        env=environment,
        check=True,
    )
    # Stores textwrap.dedent('\n        from fastapi.testclient import TestClient\n        from app.main import app\n\n        with T in script.
    script = textwrap.dedent(
        """
        from fastapi.testclient import TestClient
        from app.config import settings
        from app.main import app

        class TestRedis:
            def __init__(self):
                self.count = 0

            def eval(self, script, number_of_keys, key, window_seconds):
                self.count += 1
                return self.count, window_seconds

        test_redis = TestRedis()
        settings.redis_url = "redis://test.invalid"
        import app.main as main
        main._get_redis_client = lambda _: test_redis

        with TestClient(app) as client:
            login = client.post("/api/auth/login", json={
                "email": "bootstrap@example.com", "password": "IntegrationPassword123!"
            })
            assert login.status_code == 200, login.text
            token = login.json()["data"]["token"]
            user = client.post("/api/users", headers={"Authorization": f"Bearer {token}"}, json={
                "email": "pm@example.com", "password": "IntegrationPassword123!",
                "firstName": "Test", "lastName": "Manager", "role": "PM", "psNumber": "12345"
            })
            assert user.status_code == 201, user.text
            login = client.post("/api/auth/login", json={
                "email": "pm@example.com", "password": "IntegrationPassword123!"
            })
            assert login.status_code == 200, login.text
        """
    )
    subprocess.run([sys.executable, "-c", script], cwd=backend_dir, env=environment, check=True)
