import time

from app import matching


class _SlowConvex:
    def query(self, fn: str, args: dict) -> object:
        time.sleep(25)
        return None


def test_match_returns_within_budget_when_convex_hangs(monkeypatch):
    monkeypatch.setenv("MATCH_TIMEOUT_S", "2.5")
    monkeypatch.delenv("XAI_API_KEY", raising=False)
    monkeypatch.delenv("GROK_API_KEY", raising=False)
    started = time.monotonic()
    out = matching.match_input(
        "humans use 10% of their brain",
        convex_client=_SlowConvex(),
    )
    elapsed = time.monotonic() - started
    assert elapsed < 3.5
    assert out["kind"] in {"fresh", "unrelated", "skipped"}