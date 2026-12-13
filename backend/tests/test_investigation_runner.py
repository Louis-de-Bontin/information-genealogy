"""Worker failure surfaces failed status via Convex (fake client)."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))

os.environ.setdefault("CONVEX_URL", "https://example.invalid")
os.environ.setdefault("WORKER_SECRET", "test-worker-secret")


class FakeConvex:
    def __init__(self) -> None:
        self.mutations: list[tuple[str, dict]] = []
        self.cancelled = False

    def query(self, name: str, args: dict) -> dict:
        return {"cancelled": self.cancelled, "revision": 0, "lastSeq": None}

    def mutation(self, name: str, payload: dict) -> dict:
        self.mutations.append((name, payload))
        return {"accepted": True, "revision": 1}


def test_worker_failure_writes_fail_investigation(monkeypatch):
    from app import investigation_runner as runner

    fake = FakeConvex()
    monkeypatch.setattr(runner, "_convex", lambda: fake)

    def boom(*_a, **_k):
        raise ValueError("Exa HTTP 503")

    monkeypatch.setattr(runner, "investigate_with_exa", boom)
    monkeypatch.setattr(runner, "resolve_mode", lambda _m=None: "replay")

    out = runner.run_investigation("inv123", "Humans use 10% of their brains", reused=False)
    assert out["status"] == "failed"
    fails = [m for m in fake.mutations if m[0] == "investigations:failInvestigation"]
    assert len(fails) == 1
    assert "503" in fails[0][1]["message"] or "ValueError" in fails[0][1]["message"]