"""Offline judge on synthetic non-demo pages: origin, edges, verdict."""

from ai_layer.engine import build_graph_result, judge_offline, select_mentions


def _export(claim: str, pages: list[dict]) -> dict:
    return {
        "input": {"claim_text": claim, "raw": claim},
        "origin_candidate": None,
        "mentions": pages,
    }


def _page(
    pid: str,
    url: str,
    published: str,
    text: str,
    *,
    figure_match: bool | None = None,
) -> dict:
    return {
        "id": pid,
        "url": url,
        "domain": url.split("/")[2],
        "platform": "web",
        "title": text[:60],
        "published_date": published,
        "date_quality": "ok",
        "highlights": [text],
        "snippet": text,
        "found_by": ["q1"],
        "rank": {"q1": 1},
        "figures": [],
        "claim_figure_match": figure_match,
        "names_origin_domain": False,
    }


def test_great_wall_style_origin_and_non_star_graph():
    claim = "The Great Wall of China is visible from space with the naked eye"
    pages = [
        _page(
            "m_old",
            "https://archive.example/1995/wall-width",
            "1995-06-01T00:00:00.000Z",
            "A 1995 feature on wall width at different sections.",
            figure_match=None,
        ),
        _page(
            "m_origin",
            "https://science.example/2005/wall-myth",
            "2005-03-10T00:00:00.000Z",
            "The Great Wall of China is not visible from space with the naked eye, astronomers say.",
            figure_match=None,
        ),
        _page(
            "m_mid",
            "https://blog.example/2008/wall-rumor",
            "2008-04-01T00:00:00.000Z",
            "Blog posts repeat that the Great Wall of China is visible from space with the naked eye.",
            figure_match=None,
        ),
        _page(
            "m_echo",
            "https://news.example/2010/wall-space",
            "2010-08-01T00:00:00.000Z",
            "Articles still claim the Great Wall of China is visible from space with the naked eye.",
            figure_match=None,
        ),
    ]
    export = _export(claim, pages)
    export["origin_candidate"] = {"mention_id": "m_origin", "basis": "test", "confidence": "heuristic"}
    selected = select_mentions(export)
    assert any(m["id"] == "m_origin" for m in selected)
    offline = judge_offline(selected, export)
    origin = next(j for j in offline if j.is_origin)
    assert origin.id == "m_origin"
    parents = {j.id: j.parent_id for j in offline if j.parent_id}
    assert len(parents) >= 1
    assert not all(pid == origin.id for pid in parents.values())
    result = build_graph_result(export, judge="offline")
    assessment = result.graph["conclusion"]["assessment"]
    assert assessment in {"contradicted", "unresolved", "mixed"}


def test_brain_myth_debunk_origin():
    claim = "People only use ten percent of their brain"
    pages = [
        _page(
            "m_debunk",
            "https://science.example/brain-myth",
            "1999-01-01T00:00:00.000Z",
            "There is no evidence people only use ten percent of their brain.",
            figure_match=None,
        ),
        _page(
            "m_pop",
            "https://mag.example/brain",
            "2012-05-01T00:00:00.000Z",
            "Popular articles insist we only use ten percent of our brain capacity.",
            figure_match=None,
        ),
    ]
    export = _export(claim, pages)
    export["origin_candidate"] = {"mention_id": "m_debunk", "basis": "test", "confidence": "heuristic"}
    result = build_graph_result(export, judge="offline")
    roles = {n["id"]: n["role"] for n in result.graph["nodes"]}
    assert roles["m_debunk"] == "primary_evidence"
    assert result.graph["conclusion"]["assessment"] in {"contradicted", "unresolved", "mixed"}