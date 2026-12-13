"""Exa record/replay cache and per-run call cap (no network)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from ai_layer.exa_client import ExaCallBudgetExceeded, ExaClient, ExaError, resolve_mode
from ai_layer import exa_replay


@pytest.fixture
def isolated_cache(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("EXA_CACHE_DIR", str(tmp_path))
    monkeypatch.setenv("EXA_API_KEY", "test-key")
    return tmp_path


def test_replay_cache_hit_skips_live(isolated_cache, monkeypatch):
    calls = {"n": 0}

    def fake_search_sdk(body):
        calls["n"] += 1
        return {
            "requestId": "a",
            "resolvedSearchType": "auto",
            "results": [
                {
                    "id": "https://example.com/a",
                    "url": "https://example.com/a",
                    "title": "A",
                    "highlights": ["humans use ten percent of brain capacity"],
                    "highlightScores": [],
                }
            ],
            "searchTime": 0,
            "costDollars": {"total": 0},
        }

    client = ExaClient(mode="replay")
    monkeypatch.setattr(client, "_search_live_sdk", lambda body: fake_search_sdk(body))

    first = client.search("humans use ten percent of brain", num_results=3)
    assert len(first["results"]) == 1
    assert calls["n"] == 1

    second = client.search("humans use ten percent of brain", num_results=3)
    assert len(second["results"]) == 1
    assert calls["n"] == 1


def test_offline_cache_miss_raises(isolated_cache, monkeypatch):
    monkeypatch.setattr(
        ExaClient,
        "_search_live_sdk",
        lambda self, body: pytest.fail("network should not run"),
    )
    client = ExaClient(mode="offline")
    with pytest.raises(ExaError, match="offline cache miss"):
        client.search("missing query")


def test_call_cap(isolated_cache, monkeypatch):
    monkeypatch.setenv("EXA_MAX_CALLS_PER_RUN", "2")

    def fake_search_sdk(body):
        return {
            "requestId": "a",
            "resolvedSearchType": "auto",
            "results": [],
            "searchTime": 0,
            "costDollars": {"total": 0},
        }

    client = ExaClient(mode="live")
    monkeypatch.setattr(client, "_search_live_sdk", lambda body: fake_search_sdk(body))
    client.search("one")
    client.search("two")
    with pytest.raises(ExaCallBudgetExceeded):
        client.search("three")


def test_resolve_mode_explicit_offline():
    assert resolve_mode("offline", api_key="k") == "offline"