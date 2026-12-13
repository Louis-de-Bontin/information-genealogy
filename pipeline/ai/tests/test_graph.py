import json

from ai_layer.checks import validate_graph
from ai_layer.cli import main
from ai_layer.demo_input import load_demo_exa
from ai_layer.engine import (
    build_graph,
    extract_quote,
    mention_published_at,
    reconcile,
    select_mentions,
)
from ai_layer.engine import Judgment


DIGIDAY = "m_660b034493"
TECHCRUNCH = "m_1491b774fb"
TUBEFILTER = "m_8573e3e243"
CAPTION = "m_d519cd1e76"
MAGISTO = "m_30877e1e10"
SUSPECT = "m_03bc61b689"
DROPPED = ("m_7493f875dd", "m_df409a3dc5")


def _graph():
    return build_graph(load_demo_exa())


def test_digiday_quote_is_the_publishers_sentence():
    exa = load_demo_exa()
    digiday = next(mention for mention in exa["mentions"] if mention["id"] == DIGIDAY)
    text = extract_quote(digiday)
    assert "according to multiple publishers" in text.lower()
    assert "littlethings" not in text.lower()


def test_known_pair_digiday_to_techcrunch():
    graph = _graph()
    errors = validate_graph(graph)
    assert errors == [], errors

    nodes = {node["id"]: node for node in graph["nodes"]}
    origin = nodes[DIGIDAY]
    assert origin["role"] == "primary_evidence"
    assert origin["at"] == 1463457625000
    assert "multiple publishers" in origin["excerpt"].lower()

    techcrunch = nodes[TECHCRUNCH]
    assert techcrunch["role"] == "reports"
    assert "new study" in techcrunch["excerpt"].lower()

    edge = next(item for item in graph["edges"] if item["fromId"] == TECHCRUNCH)
    assert edge["toId"] == DIGIDAY
    assert edge["kind"] == "possible_derivation"
    assert "new study" in edge["evidence"]["quote"].lower()
    wording = next(item for item in graph["milestones"] if item["kind"] == "wording_changed" and TECHCRUNCH in item["nodeIds"])
    assert "new study" in wording["title"].lower()
    assert wording["edgeIds"]
    assert isinstance(wording["detail"], str)
    assert graph["reaction"]["status"] == "unavailable"
    assert graph["conclusion"]["assessment"] == "mixed"


def test_citation_debunk_and_filters():
    graph = _graph()
    nodes = {node["id"]: node for node in graph["nodes"]}

    tubefilter = next(item for item in graph["edges"] if item["fromId"] == TUBEFILTER)
    assert tubefilter["toId"] == DIGIDAY
    assert tubefilter["kind"] == "cites"

    assert nodes[CAPTION]["role"] == "clarifies"
    caption_edge = next(item for item in graph["edges"] if item["fromId"] == CAPTION)
    assert caption_edge["kind"] == "corrects"

    assert nodes[MAGISTO]["at"] is None
    magisto_edge = next(item for item in graph["edges"] if item["fromId"] == MAGISTO)
    assert magisto_edge["kind"] == "possible_derivation"
    assert magisto_edge["toId"] == TECHCRUNCH

    assert nodes[SUSPECT]["at"] is None
    for dropped in DROPPED:
        assert dropped not in nodes

    assert sum(node["role"] == "primary_evidence" for node in graph["nodes"]) == 1
    assert "isExample" not in graph["investigation"]
    assert graph["reaction"]["buckets"] == []


def test_empty_export_is_a_valid_graph():
    graph = build_graph({"input": {"claim_text": "A claim with no pages", "raw": "A claim"}, "mentions": []})
    assert graph["nodes"] == []
    assert graph["conclusion"] is None
    assert graph["investigation"]["status"] == "researching"
    assert validate_graph(graph) == []


def test_grok_without_a_key_uses_the_offline_judge(monkeypatch):
    monkeypatch.delenv("XAI_API_KEY", raising=False)
    monkeypatch.delenv("GROK_API_KEY", raising=False)
    graph = build_graph(load_demo_exa(), judge="grok")
    edge = next(item for item in graph["edges"] if item["fromId"] == TECHCRUNCH)
    assert edge["kind"] == "possible_derivation"
    assert edge["toId"] == DIGIDAY
    assert validate_graph(graph) == []


def test_reconcile_drops_a_later_parent():
    offline = [
        Judgment(
            id="early",
            text="As much as 85 percent of video views happen with the sound off, according to multiple publishers.",
            stance="reports_original",
            cluster_id="c_origin",
            independence="independent",
            is_origin=True,
            published_at="2016-05-17T00:00:00.000Z",
            source_name="digiday.com",
        ),
        Judgment(
            id="later",
            text="A new study reports that 85 percent of Facebook videos are played with the audio turned off.",
            stance="repeats_as_fact",
            cluster_id="c_mutated_all_facebook",
            independence="repetition",
            is_origin=False,
            published_at="2016-06-15T00:00:00.000Z",
            source_name="techcrunch.com",
            parent_id="early",
            edge_type="mutated-to",
            confidence=0.62,
            evidence="offline",
        ),
    ]
    grok = [
        Judgment(
            id="later",
            text=offline[1].text,
            stance="repeats_as_fact",
            cluster_id="c_mutated_all_facebook",
            independence="repetition",
            is_origin=False,
            published_at=offline[1].published_at,
            parent_id="later",
            edge_type="derived-from",
            confidence=0.9,
            evidence="points at itself",
        )
    ]
    merged = reconcile(offline, grok)
    later = next(item for item in merged if item.id == "later")
    assert later.parent_id == "early"
    assert later.edge_type == "mutated-to"
    assert merged[0].is_origin is True


def test_select_keeps_origin_drops_misses_and_caps():
    origin = _mention(0, rank=1)
    missed = _mention(1, rank=1, match=False)
    fillers = [_mention(index, rank=index, year="2016") for index in range(2, 50)]
    late = _mention(90, rank=80, year="2026")
    undated = [_mention(100 + index, rank=index + 1, dated=False) for index in range(8)]
    exa = {
        "input": {"claim_text": "85% of Facebook videos are watched without sound"},
        "origin_candidate": {"mention_id": origin["id"]},
        "mentions": [origin, missed, late, *undated, *fillers],
    }
    selected = select_mentions(exa)
    ids = [mention["id"] for mention in selected]
    assert origin["id"] in ids
    assert missed["id"] not in ids
    assert late["id"] in ids
    assert len(selected) <= 40
    assert sum(1 for mention in selected if mention_published_at(mention) is None) <= 5


def test_cli_demo_writes_a_valid_file(tmp_path):
    output = tmp_path / "d1-graph.json"
    assert main(["demo", "-o", str(output)]) == 0
    graph = json.loads(output.read_text(encoding="utf-8"))
    assert validate_graph(graph) == []
    assert graph["investigation"]["claim"].startswith("85%")


def _mention(i, *, year="2016", rank=1, match=True, dated=True):
    return {
        "id": f"m_{i:010d}",
        "url": f"https://example.com/p/{i}",
        "domain": "example.com",
        "title": "85 percent",
        "published_date": f"{year}-06-01T00:00:00.000Z" if dated else None,
        "date_quality": "ok" if dated else "missing",
        "highlights": ["85% of videos were watched with the sound off."],
        "snippet": "85% of videos were watched with the sound off.",
        "rank": {"q1": rank},
        "claim_figure_match": match,
        "names_origin_domain": False,
        "snapshot_version_date": None,
    }
