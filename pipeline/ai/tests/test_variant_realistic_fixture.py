import json
from pathlib import Path

from ai_layer.checks import validate_playback
from ai_layer.variant_merge import merge_variant_playback
from test_variant_extend import _variant_exa_export

_FIXTURE = Path(__file__).resolve().parent / "fixtures" / "brain_10pct_saved_run.json"


def test_variant_merge_from_realistic_saved_run_fixture():
    saved = json.loads(_FIXTURE.read_text(encoding="utf-8"))
    existing = saved["playback"]
    focal = existing["investigation"]["claim"]
    new_claim = "Humans use 15% of their brains"
    merged = merge_variant_playback(
        existing,
        investigation_id=saved["id"],
        raw_input=new_claim,
        new_claim=new_claim,
        ancestor_claim=focal,
        exa_export=_variant_exa_export(),
        judge="offline",
    )
    assert merged["investigation"]["claim"] == focal
    assert merged["investigation"]["question"] == existing["investigation"]["question"]
    assert len(merged["nodes"]) > len(existing["nodes"])
    for milestone in merged.get("milestones") or []:
        node_times = [
            next(n["at"] for n in merged["nodes"] if n["id"] == nid)
            for nid in milestone.get("nodeIds") or []
            if any(n["id"] == nid for n in merged["nodes"])
        ]
        if node_times:
            expected = (
                min(node_times)
                if milestone.get("kind") == "earliest_observed"
                else max(node_times)
            )
            assert milestone["at"] == expected
    assert validate_playback(merged) == []