import json
from pathlib import Path

from ai_layer.checks import validate_playback
from ai_layer.variant_merge import merge_variant_playback

_FIXTURE = Path(__file__).resolve().parents[3] / "data" / "cache" / "demo-claim-playback.real.json"


def test_variant_merge_adds_mutated_edge_and_valid_shape():
    existing = json.loads(_FIXTURE.read_text(encoding="utf-8"))
    ancestor = str(existing["investigation"].get("claim") or "briefings claim")
    new_claim = "Trump was briefed twice on foreign nuclear intervention"
    playback = merge_variant_playback(
        existing,
        investigation_id="test-inv",
        raw_input=new_claim,
        new_claim=new_claim,
        ancestor_claim=ancestor,
        exa_export=None,
        judge="offline",
    )
    assert playback["investigation"]["status"] == "ready"
    variant_edges = [
        e
        for e in playback["edges"]
        if e.get("evidence", {}).get("mutationSummary") or "vin_" in str(e.get("fromId", ""))
    ]
    assert variant_edges, "expected a mutated-to style edge"
    assert playback["nodes"], "graph should retain nodes"
    assert validate_playback(playback) == []