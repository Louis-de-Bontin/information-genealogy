import time

from app.matching import match_ceiling_s, run_match_endpoint


def test_match_endpoint_respects_ceiling_without_convex(monkeypatch):
    monkeypatch.setenv("MATCH_TIMEOUT_S", "3")
    monkeypatch.delenv("XAI_API_KEY", raising=False)
    monkeypatch.delenv("GROK_API_KEY", raising=False)
    started = time.monotonic()
    out = run_match_endpoint("humans use 10% brain", None)
    elapsed = time.monotonic() - started
    assert elapsed < match_ceiling_s() + 0.5
    assert out["kind"] in {"fresh", "unrelated", "skipped"}