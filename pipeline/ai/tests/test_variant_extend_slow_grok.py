import time

from ai_layer.checks import validate_playback
from ai_layer.variant_merge import merge_variant_playback
from test_variant_extend import _existing_graph, _variant_exa_export


def test_slow_grok_judge_falls_back_and_returns_merged_graph(monkeypatch):
    monkeypatch.setenv("AI_MAX_VARIANT_NEW_NODES", "4")

    def slow_grok(*_args, **kwargs):
        time.sleep(30)
        return kwargs.get("offline") or []

    monkeypatch.setattr("ai_layer.variant_merge.judge_variant_additions_grok", slow_grok)
    monkeypatch.setattr("ai_layer.variant_merge._pick_parent_with_grok", lambda *_a, **_k: "n0")

    existing = _existing_graph(6)
    new_claim = "Humans use 15% of their brains"
    started = time.monotonic()
    merged = merge_variant_playback(
        existing,
        investigation_id="run1",
        raw_input=new_claim,
        new_claim=new_claim,
        ancestor_claim="Humans use only 10% of their brains",
        exa_export=_variant_exa_export(),
        judge="grok",
    )
    elapsed = time.monotonic() - started

    assert elapsed < 25.0
    assert merged["investigation"]["claim"] == "Humans use only 10% of their brains"
    assert len(merged["nodes"]) > len(existing["nodes"])
    assert validate_playback(merged) == []