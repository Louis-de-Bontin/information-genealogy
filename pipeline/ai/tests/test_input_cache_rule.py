"""Keep in sync with convex/lib/inputCache.ts."""

from __future__ import annotations

INPUT_CACHE_MS = 3 * 60 * 60 * 1000
STALE_IN_PROGRESS_MS = 2 * 60 * 1000


def is_active_cache_candidate(doc: dict, now: int) -> bool:
    if doc.get("cancelled"):
        return False
    status = doc["playback"]["investigation"]["status"]
    if status == "failed":
        return False
    if status == "ready":
        return now - doc["_creationTime"] < INPUT_CACHE_MS
    if status in {"queued", "researching"}:
        if doc.get("revision", 0) == 0 and now - doc["_creationTime"] > STALE_IN_PROGRESS_MS:
            return False
        return now - doc["_creationTime"] < INPUT_CACHE_MS
    return False


def test_failed_never_reused():
    now = 1_000_000
    doc = {
        "cancelled": False,
        "revision": 1,
        "_creationTime": now - 60_000,
        "playback": {"investigation": {"status": "failed"}},
    }
    assert is_active_cache_candidate(doc, now) is False


def test_stale_queued_not_reused():
    now = 1_000_000
    doc = {
        "cancelled": False,
        "revision": 0,
        "_creationTime": now - STALE_IN_PROGRESS_MS - 1,
        "playback": {"investigation": {"status": "queued"}},
    }
    assert is_active_cache_candidate(doc, now) is False


def test_ready_within_window_reused():
    now = 1_000_000
    doc = {
        "cancelled": False,
        "revision": 3,
        "_creationTime": now - 60_000,
        "playback": {"investigation": {"status": "ready"}},
    }
    assert is_active_cache_candidate(doc, now) is True