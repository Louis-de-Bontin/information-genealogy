import time

from fastapi.testclient import TestClient

from app.deadline import DeadlineExceeded
from app.main import app


class _HangOnQuery:
    def __init__(self, url: str) -> None:
        self.url = url

    def query(self, *_args, **_kwargs) -> None:
        time.sleep(30)


def test_match_endpoint_respects_ceiling_with_hanging_queries(monkeypatch):
    monkeypatch.setenv("CONVEX_URL", "http://127.0.0.1:9")
    monkeypatch.setenv("MATCH_TIMEOUT_S", "3")
    monkeypatch.delenv("XAI_API_KEY", raising=False)
    monkeypatch.delenv("GROK_API_KEY", raising=False)
    monkeypatch.setattr("app.matching.is_convex_reachable", lambda _url, **_kw: True)
    monkeypatch.setattr("app.matching.open_convex_client", lambda _url, **_kw: _HangOnQuery(_url))

    client = TestClient(app)
    started = time.monotonic()
    response = client.post("/investigations/match", json={"input": "humans use 10% brain"})
    elapsed = time.monotonic() - started

    assert response.status_code == 200
    assert elapsed < 5.5
    assert response.json()["kind"] in {"fresh", "unrelated", "skipped"}


def test_match_endpoint_skips_convex_when_client_open_times_out(monkeypatch):
    monkeypatch.setenv("CONVEX_URL", "http://127.0.0.1:9")
    monkeypatch.setenv("MATCH_TIMEOUT_S", "3")
    monkeypatch.delenv("XAI_API_KEY", raising=False)
    monkeypatch.delenv("GROK_API_KEY", raising=False)
    monkeypatch.setattr("app.matching.is_convex_reachable", lambda _url, **_kw: True)

    def slow_open(_url: str, **_kw: object) -> _HangOnQuery:
        raise DeadlineExceeded("constructor timed out")

    monkeypatch.setattr("app.matching.open_convex_client", slow_open)

    client = TestClient(app)
    started = time.monotonic()
    response = client.post("/investigations/match", json={"input": "humans use 10% brain"})
    elapsed = time.monotonic() - started

    assert response.status_code == 200
    assert elapsed < 5.5