from ai_layer.checks import validate_playback
from ai_layer.variant_merge import merge_variant_playback


def _existing_graph(node_count: int = 24) -> dict:
    nodes = []
    for i in range(node_count):
        nodes.append(
            {
                "id": f"n{i}",
                "url": f"https://example.com/page-{i}",
                "title": f"Source {i}",
                "publisher": "Example",
                "excerpt": "Scientists say humans use only 10% of their brains.",
                "at": 1_600_000_000_000 + i * 86_400_000,
                "role": "primary_evidence" if i == 0 else "repeats",
            }
        )
    return {
        "investigation": {
            "id": "run1",
            "status": "ready",
            "claim": "Humans use only 10% of their brains",
            "question": "Humans use only 10% of their brains",
        },
        "nodes": nodes,
        "edges": [],
        "milestones": [],
        "reaction": {"status": "unavailable", "buckets": []},
        "conclusion": {"assessment": "mixed", "summary": "The 10% figure circulates widely.", "unresolved": []},
    }


def _variant_exa_export() -> dict:
    return {
        "mentions": [
            {
                "id": "exa_v1",
                "url": "https://blog.example/15-percent",
                "domain": "blog.example",
                "platform": "web",
                "title": "Fifteen percent myth",
                "published_date": "2020-06-01T00:00:00+00:00",
                "date_quality": "ok",
                "highlights": ["Some claim humans use 15% of their brains."],
                "snippet": "Some claim humans use 15% of their brains.",
                "found_by": ["variant"],
                "rank": {"variant": 1},
                "figures": [15.0],
                "claim_figure_match": True,
                "names_origin_domain": False,
            },
        ]
    }


def test_variant_keeps_focal_claim_and_grows_nodes(monkeypatch):
    monkeypatch.setenv("AI_MAX_NODES", "24")
    monkeypatch.setenv("AI_MAX_VARIANT_NEW_NODES", "4")
    existing = _existing_graph(24)
    new_claim = "Humans use 15% of their brains"
    merged = merge_variant_playback(
        existing,
        investigation_id="run1",
        raw_input=new_claim,
        new_claim=new_claim,
        ancestor_claim="Humans use only 10% of their brains",
        exa_export=_variant_exa_export(),
        judge="offline",
    )
    inv = merged["investigation"]
    assert inv["claim"] == "Humans use only 10% of their brains"
    assert inv["question"] == "Humans use only 10% of their brains"
    assert len(merged["nodes"]) >= 25
    summary = (merged.get("conclusion") or {}).get("summary") or ""
    assert "15%" in summary or "variant" in summary.lower()
    assert validate_playback(merged) == []