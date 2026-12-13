from ai_layer.checks import validate_playback
from ai_layer.variant_merge import merge_variant_playback
from test_variant_extend import _existing_graph, _variant_exa_export


def test_variant_merge_adds_mutated_edge_and_valid_shape():
    existing = _existing_graph(8)
    new_claim = "Humans use 15% of their brains"
    playback = merge_variant_playback(
        existing,
        investigation_id="test-inv",
        raw_input=new_claim,
        new_claim=new_claim,
        ancestor_claim="Humans use only 10% of their brains",
        exa_export=_variant_exa_export(),
        judge="offline",
    )
    assert playback["investigation"]["status"] == "ready"
    assert playback["investigation"]["claim"] == "Humans use only 10% of their brains"
    variant_edges = [
        e
        for e in playback["edges"]
        if (e.get("evidence") or {}).get("mutationSummary") or "vin_" in str(e.get("fromId", ""))
    ]
    assert variant_edges, "expected a mutated-to style edge"
    assert len(playback["nodes"]) > len(existing["nodes"])
    assert validate_playback(playback) == []