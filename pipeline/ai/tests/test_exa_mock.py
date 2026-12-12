"""Mock Exa results flow into InvestigationPlayback. No network."""

import json
import socket
from pathlib import Path

from jsonschema import Draft202012Validator

from ai_layer.checks import validate_graph
from ai_layer.cli import main
from ai_layer.exa_adapt import date_quality, mention_id
from ai_layer.exa_client import (
    FIXTURE_PATH,
    ExaClient,
    ExaNotConfigured,
    resolve_mode,
)
from ai_layer.exa_flow import investigate_with_exa
from ai_layer.paths import EXA_SCHEMA_PATH

DIGIDAY = "https://digiday.com/media/silent-world-facebook-video/"
TECHCRUNCH = (
    "https://techcrunch.com/2016/06/14/"
    "facebook-content-and-brand-strategies-that-win-in-a-silent-auto-play-world/"
)
TUBEFILTER = "https://www.tubefilter.com/2016/05/17/85-percent-facebook-video-views-without-volume/"
CAPTION = "https://captiongenerator.co/reports/sound-off-video-statistics"
NOISE = "https://example.com/2013/sound-art-festival"
CLAIM = "85% of Facebook videos are watched without sound"
_RESULT_KEYS = {
    "id",
    "url",
    "title",
    "publishedDate",
    "author",
    "score",
    "text",
    "highlights",
    "summary",
}


def _block_sockets(monkeypatch):
    def blocked(*_args, **_kwargs):
        raise AssertionError("mock Exa opened a socket")

    monkeypatch.setattr(socket, "socket", blocked)


def test_fixture_matches_search_result_shape():
    payload = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    assert payload["requestId"]
    assert payload["costDollars"]["total"] == 0.007
    assert len(payload["results"]) == 5
    for result in payload["results"]:
        missing = _RESULT_KEYS - result.keys()
        assert not missing, missing
        assert isinstance(result["highlights"], list) and result["highlights"]
        assert isinstance(result["highlightScores"], list)


def test_resolve_mode_defaults_to_mock_without_a_key():
    assert resolve_mode(None, api_key="") == "mock"
    assert resolve_mode(None, api_key="present") == "live"
    assert resolve_mode("mock", api_key="present") == "mock"


def test_live_without_a_key_fails_before_any_call():
    try:
        ExaClient(mode="live", api_key="")
    except ExaNotConfigured as exc:
        assert "EXA_API_KEY" in str(exc)
    else:
        raise AssertionError("live mode without a key should fail")


def test_mock_search_filters_windows_and_skips_the_sdk(monkeypatch):
    _block_sockets(monkeypatch)

    def boom():
        raise AssertionError("exa-py was loaded")

    client = ExaClient(mode="mock", api_key="present", sdk_loader=boom)
    main_results = client.search(CLAIM, num_results=10)
    assert [item["url"] for item in main_results["results"]][0] == DIGIDAY
    assert main_results["costDollars"]["total"] == 0
    assert main_results["results"][0]["score"] == 0.94
    assert main_results["results"][0]["text"]
    assert main_results["results"][0]["summary"]

    origin = client.search(CLAIM, end_published_date="2016-12-31T23:59:59Z")
    origin_urls = {item["url"] for item in origin["results"]}
    assert CAPTION not in origin_urls
    assert DIGIDAY in origin_urls

    recent = client.search(CLAIM, start_published_date="2026-07-16T00:00:00Z")
    assert [item["url"] for item in recent["results"]] == [CAPTION]


def test_mock_contents_reports_status_per_url():
    client = ExaClient(mode="mock", api_key="")
    payload = client.get_contents([DIGIDAY, "https://example.com/missing"])
    assert payload["results"][0]["url"] == DIGIDAY
    assert payload["results"][0]["highlights"]
    statuses = {item["id"]: item["status"] for item in payload["statuses"]}
    assert statuses[DIGIDAY] == "success"
    assert statuses["https://example.com/missing"] == "error"


def test_live_stub_calls_exa_py_with_highlights_and_no_network():
    seen = {}

    class FakeResult:
        id = DIGIDAY
        url = DIGIDAY
        title = "Digiday"
        published_date = "2016-05-17T04:00:25.000Z"
        author = "Sahil Patel"
        score = 0.5
        text = (
            "As much as 85 percent of video views happen with the sound off, "
            "according to multiple publishers."
        )
        highlights = [text]
        highlight_scores = [0.4]
        summary = "Publishers told Digiday that about 85 percent of views are silent."

    class FakeResponse:
        results = [FakeResult()]
        request_id = "abc123"
        search_time = 1.5
        cost_dollars = {"total": 0.007}

    class FakeExa:
        def __init__(self, api_key):
            seen["key"] = api_key

        def search(self, query, **kwargs):
            seen["query"] = query
            seen["kwargs"] = kwargs
            return FakeResponse()

    client = ExaClient(mode="live", api_key="test-key-not-real", sdk_loader=lambda: FakeExa)
    payload = client.search(CLAIM, num_results=4, end_published_date="2016-12-31T23:59:59Z")
    assert seen["key"] == "test-key-not-real"
    assert seen["query"] == CLAIM
    assert seen["kwargs"]["num_results"] == 4
    assert seen["kwargs"]["end_published_date"] == "2016-12-31T23:59:59Z"
    assert "start_published_date" not in seen["kwargs"]
    assert seen["kwargs"]["contents"]["highlights"]["max_characters"] == 400
    result = payload["results"][0]
    assert result["publishedDate"].startswith("2016-05-17")
    assert result["score"] == 0.5
    assert result["highlights"]
    assert payload["costDollars"]["total"] == 0.007
    assert "test-key-not-real" not in json.dumps(payload)


def test_date_quality_and_mention_ids():
    assert mention_id(DIGIDAY) == "m_660b034493"
    assert mention_id(TUBEFILTER) == "m_8573e3e243"
    assert mention_id(TECHCRUNCH) == "m_1491b774fb"
    assert date_quality(DIGIDAY, "2016-05-17T04:00:25.000Z") == "ok"
    assert date_quality("https://example.com/undated", None) == "missing"
    assert (
        date_quality(
            "http://kenvietblog.blogspot.com/2016/05/post.html",
            "2026-11-15T15:11:00.000Z",
        )
        == "suspect_url_year_mismatch"
    )


def test_mock_exa_flows_into_playback(monkeypatch):
    _block_sockets(monkeypatch)
    monkeypatch.delenv("EXA_API_KEY", raising=False)
    monkeypatch.delenv("EXA_MODE", raising=False)

    run = investigate_with_exa(CLAIM)
    assert run.mode == "mock"
    assert run.result.judge == "offline"
    errors = validate_graph(run.result.graph)
    assert errors == [], errors

    schema = json.loads(EXA_SCHEMA_PATH.read_text(encoding="utf-8"))
    schema_errors = sorted(
        Draft202012Validator(schema, format_checker=Draft202012Validator.FORMAT_CHECKER).iter_errors(
            run.export
        ),
        key=lambda err: list(err.path),
    )
    assert schema_errors == [], [err.message for err in schema_errors]

    export_urls = {mention["url"] for mention in run.export["mentions"]}
    assert NOISE in export_urls
    noise = next(mention for mention in run.export["mentions"] if mention["url"] == NOISE)
    assert noise["claim_figure_match"] is False
    assert all("score" not in mention for mention in run.export["mentions"])
    assert run.export["budget"]["live_calls"] == 0
    assert run.export["budget"]["cost_dollars_original"] == 0
    assert run.export["origin_candidate"]["mention_id"] == mention_id(DIGIDAY)
    by_search = {item["id"]: item for item in run.export["searches"]}
    assert by_search["q2"]["num_results"] == 1
    assert by_search["q2"]["served_from_cache"] is True
    assert by_search["q3"]["num_results"] == 4
    years = {item["period"]: item["count"] for item in run.export["timeline"]["by_year"]}
    assert years["2016"] == 3

    nodes = {node["url"]: node for node in run.result.graph["nodes"]}
    assert NOISE not in nodes
    origin = nodes[DIGIDAY]
    assert origin["role"] == "primary_evidence"
    assert "according to multiple publishers" in origin["excerpt"].lower()
    assert "littlethings" not in origin["excerpt"].lower()

    tech = nodes[TECHCRUNCH]
    assert "new study" in tech["excerpt"].lower()
    edge = next(item for item in run.result.graph["edges"] if item["fromId"] == tech["id"])
    assert edge["toId"] == origin["id"]
    assert edge["kind"] == "possible_derivation"
    assert edge["evidence"]["url"] == TECHCRUNCH

    tube = next(item for item in run.result.graph["edges"] if item["fromId"] == nodes[TUBEFILTER]["id"])
    assert tube["toId"] == origin["id"]
    assert tube["kind"] == "cites"

    assert nodes[CAPTION]["role"] == "clarifies"
    wording = [
        item
        for item in run.result.graph["milestones"]
        if item["kind"] == "wording_changed" and tech["id"] in item["nodeIds"]
    ]
    assert wording
    assert run.result.graph["conclusion"]["assessment"] == "mixed"
    assert run.result.graph["reaction"]["status"] == "unavailable"


def test_cli_summary_prints_role_title_url(tmp_path, monkeypatch, capsys):
    _block_sockets(monkeypatch)
    monkeypatch.delenv("EXA_API_KEY", raising=False)
    monkeypatch.delenv("EXA_MODE", raising=False)
    playback_path = tmp_path / "playback.json"
    code = main(
        [
            "exa",
            CLAIM,
            "--mode",
            "mock",
            "--summary",
            "-o",
            str(playback_path),
        ]
    )
    assert code == 0
    err = capsys.readouterr().err
    assert "4 nodes" in err
    assert "judge=offline" in err
    assert "mode=mock" in err
    assert "primary_evidence" in err
    assert "https://digiday.com/media/silent-world-facebook-video/" in err
    playback = json.loads(playback_path.read_text(encoding="utf-8"))
    assert validate_graph(playback) == []


def test_md_report_alongside_json(tmp_path, monkeypatch):
    _block_sockets(monkeypatch)
    monkeypatch.delenv("EXA_API_KEY", raising=False)
    monkeypatch.delenv("EXA_MODE", raising=False)
    report = tmp_path / "report.md"
    playback_path = tmp_path / "playback.json"
    export_path = tmp_path / "exa.json"
    code = main(
        [
            "exa",
            CLAIM,
            "--mode",
            "mock",
            "--md",
            str(report),
            "-o",
            str(playback_path),
            "--exa-out",
            str(export_path),
        ]
    )
    assert code == 0
    text = report.read_text(encoding="utf-8")
    assert CLAIM in text
    assert "Mode: mock" in text
    assert "Judge: offline" in text
    assert "## Origin" in text
    assert "## Timeline" in text
    assert "primary_evidence" in text
    assert "digiday.com" in text
    assert "-> cites ->" in text
    assert "-> possible_derivation ->" in text
    assert "q1" in text
    assert "example.com" in text
    assert "claim figure not in the passage" in text
    assert '"schema_version"' not in text
    assert not text.lstrip().startswith("{")
    playback = json.loads(playback_path.read_text(encoding="utf-8"))
    export = json.loads(export_path.read_text(encoding="utf-8"))
    assert validate_graph(playback) == []
    assert export["schema_version"] == "0.1"


def test_md_without_a_path_writes_reports_and_skips_stdout(tmp_path, monkeypatch, capsys):
    _block_sockets(monkeypatch)
    monkeypatch.delenv("EXA_API_KEY", raising=False)
    monkeypatch.chdir(tmp_path)
    code = main(["exa", CLAIM, "--mode", "mock", "--md"])
    assert code == 0
    reports = list((tmp_path / "reports").glob("*.md"))
    assert len(reports) == 1
    assert "Mode: mock" in reports[0].read_text(encoding="utf-8")
    assert not capsys.readouterr().out.lstrip().startswith("{")


def test_example_mock_report_matches_the_format():
    path = Path(__file__).resolve().parents[1] / "examples" / "exa_mock_report.md"
    text = path.read_text(encoding="utf-8")
    assert "Mode: mock" in text
    assert "Judge: offline" in text
    assert "## Origin" in text
    assert "## Timeline" in text
    assert "primary_evidence" in text
    assert "-> cites ->" in text
    assert "claim figure not in the passage" in text


def test_cli_exa_writes_playback_and_contract(tmp_path, monkeypatch):
    _block_sockets(monkeypatch)
    monkeypatch.delenv("EXA_API_KEY", raising=False)
    monkeypatch.delenv("EXA_MODE", raising=False)
    playback_path = tmp_path / "playback.json"
    export_path = tmp_path / "exa.json"
    code = main(
        [
            "exa",
            CLAIM,
            "--mode",
            "mock",
            "-o",
            str(playback_path),
            "--exa-out",
            str(export_path),
        ]
    )
    assert code == 0
    playback = json.loads(playback_path.read_text(encoding="utf-8"))
    export = json.loads(export_path.read_text(encoding="utf-8"))
    assert validate_graph(playback) == []
    assert export["schema_version"] == "0.1"
    assert any(node["url"] == DIGIDAY for node in playback["nodes"])


def test_other_claim_warns_that_the_fixture_is_d1():
    run = investigate_with_exa("Most people mute short videos", mode="mock")
    assert any("D1 fixture" in warning for warning in run.export["warnings"])


def test_unreadable_x_post_searches_nothing(monkeypatch):
    _block_sockets(monkeypatch)
    run = investigate_with_exa("https://x.com/digiday/status/123", mode="mock")
    assert run.export["mentions"] == []
    assert run.export["searches"] == []
    assert run.result.graph["investigation"]["status"] == "researching"
    assert run.result.graph["nodes"] == []
