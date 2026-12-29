from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient
from redis.exceptions import RedisError


@pytest.fixture
def client():
    from app.main import app

    with TestClient(app) as test_client:
        yield test_client


def _login(client, email, password="wrong"):
    return client.post("/api/auth/login", json={"email": email, "password": password})


def test_rate_limit_is_per_normalized_email_and_applies_to_missing_accounts(client):
    existing_email = "hr@demo.com"
    for attempt in range(10):
        email = existing_email.upper() if attempt % 2 else existing_email
        response = _login(client, email)
        assert response.status_code == 401

    blocked = _login(client, existing_email)
    assert blocked.status_code == 429
    assert 0 < int(blocked.headers["Retry-After"]) <= 900
    assert "Too many login attempts" in blocked.json()["message"]

    missing_email = "not-a-user@example.com"
    for _ in range(10):
        assert _login(client, missing_email).status_code == 401
    missing_blocked = _login(client, missing_email)
    assert missing_blocked.status_code == 429
    assert missing_blocked.headers["Retry-After"]


def test_counter_expires_after_fixed_window(client, fake_login_redis):
    for _ in range(10):
        assert _login(client, "hr@demo.com").status_code == 401
    assert _login(client, "hr@demo.com").status_code == 429

    fake_login_redis.advance(901)
    assert _login(client, "hr@demo.com").status_code == 401


def test_limit_is_configurable(client, monkeypatch):
    from app.config import settings

    monkeypatch.setattr(settings, "login_rate_limit", 1)

    assert _login(client, "hr@demo.com").status_code == 401
    assert _login(client, "hr@demo.com").status_code == 429


def test_concurrent_attempts_share_the_atomic_counter(client):
    email = "parallel@example.com"
    with ThreadPoolExecutor(max_workers=20) as executor:
        responses = list(executor.map(lambda _: _login(client, email), range(20)))

    assert sum(response.status_code == 401 for response in responses) == 10
    blocked = [response for response in responses if response.status_code == 429]
    assert len(blocked) == 10
    assert all("Retry-After" in response.headers for response in blocked)


def test_missing_production_redis_configuration_fails_closed(client, monkeypatch):
    from app.config import settings

    monkeypatch.setattr(settings, "app_env", "production")
    monkeypatch.setattr(settings, "redis_url", None)

    response = _login(client, "hr@demo.com")

    assert response.status_code == 503
    assert "not configured" in response.json()["message"]


def test_redis_unavailable_fails_closed(client, monkeypatch):
    import app.main as main

    def unavailable(_):
        raise RedisError("private connection details")

    monkeypatch.setattr(main, "_get_redis_client", unavailable)

    response = _login(client, "hr@demo.com")

    assert response.status_code == 503
    assert "temporarily unavailable" in response.json()["message"]
