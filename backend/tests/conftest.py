import threading

import pytest


class FakeRedis:
    def __init__(self):
        self._lock = threading.Lock()
        self._counts = {}
        self._expires_at = {}
        self.now = 1_000.0

    def eval(self, script, number_of_keys, key, window_seconds):
        assert number_of_keys == 1
        assert 'redis.call("INCR"' in script
        assert 'redis.call("EXPIRE"' in script
        assert 'redis.call("TTL"' in script
        with self._lock:
            if self._expires_at.get(key, 0) <= self.now:
                self._counts.pop(key, None)
                self._expires_at.pop(key, None)
            count = self._counts.get(key, 0) + 1
            self._counts[key] = count
            if count == 1:
                self._expires_at[key] = self.now + int(window_seconds)
            ttl = max(int(self._expires_at[key] - self.now), 0)
            return count, ttl

    def advance(self, seconds):
        self.now += seconds


@pytest.fixture(autouse=True)
def fake_login_redis(monkeypatch):
    from app.config import settings
    import app.main as main

    client = FakeRedis()
    monkeypatch.setattr(settings, "redis_url", "redis://test.invalid")
    monkeypatch.setattr(settings, "login_rate_limit", 10)
    monkeypatch.setattr(settings, "login_rate_window_seconds", 900)
    monkeypatch.setattr(main, "_get_redis_client", lambda _: client)
    return client
