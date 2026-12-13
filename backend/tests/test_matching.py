from app import matching


def test_url_lookup_local_run(monkeypatch, tmp_path):
    import json

    runs = tmp_path / "runs"
    runs.mkdir()
    playback = {
        "investigation": {"id": "r1", "status": "ready", "claim": "10% brain"},
        "nodes": [{"id": "n1", "url": "https://example.com/article"}],
        "edges": [],
        "milestones": [],
        "reaction": {"status": "pending", "buckets": []},
        "conclusion": None,
    }
    (runs / "r1.json").write_text(
        json.dumps({"playback": playback, "input": "url"}),
        encoding="utf-8",
    )
    monkeypatch.setattr(matching, "_RUNS_DIR", runs)
    out = matching.match_input("https://www.example.com/article?utm_source=x", convex_client=None)
    assert out["kind"] == "url_hit"
    assert out["investigationId"] == "r1"
    assert out["nodeId"] == "n1"


def test_matching_disabled(monkeypatch):
    monkeypatch.setenv("MATCHING_ENABLED", "false")
    out = matching.match_input("any claim", convex_client=None)
    assert out["kind"] == "skipped"