"""Offline integration tests: genealogy_exa -> exa_layer_contract.json via exa_layer.gather_mentions/fetch."""
from __future__ import annotations

import json
import socket
from datetime import datetime
from urllib.parse import urlsplit

import jsonschema
import pytest

from conftest import CACHE_DIR, EXAMPLE_OUTPUT, GREAT_WALL_QUERY
from exa_layer import ExaLayerOutput, fetch, gather_mentions
from exa_layer.adapter import (SearchConfig, build_output, date_quality, figures_in, mention_id,
                               platform_of, to_contract_dict)
from exa_layer.stubs import QueryPlan
from genealogy_exa.urls import canonicalize_url


def _plan(**kw):
    kw.setdefault("cache_mode", "offline")
    return QueryPlan(claim_text=GREAT_WALL_QUERY, **kw)


def _strip(d):
    d = dict(d)
    d.pop("generated_at")
    return d


def _validate(contract, data):
    cls = jsonschema.validators.validator_for(contract)
    assert cls is jsonschema.Draft202012Validator           # contract declares draft 2020-12
    cls.check_schema(contract)
    cls(contract, format_checker=cls.FORMAT_CHECKER).validate(data)
    # jsonschema only checks date-time/uri formats when optional extra packages are installed: check by hand too
    datetime.fromisoformat(data["generated_at"])
    for m in data["mentions"]:
        u = urlsplit(m["url"])
        assert u.scheme in ("http", "https") and u.netloc
        if m["published_date"] is not None:
            datetime.fromisoformat(m["published_date"].replace("Z", "+00:00"))


@pytest.fixture
def out():
    return to_contract_dict(fetch(_plan()))


# ---------------------------------------------------------------- contract + model
def test_output_validates_against_contract(contract, out):
    _validate(contract, out)
    assert set(contract["required"]) <= set(out)


def test_output_validates_as_pydantic_model(out):
    m = ExaLayerOutput.model_validate(out)
    assert m.schema_version == "0.1"


def test_contract_example_still_validates(contract):
    """Sanity check that we read the contract the same way its author did."""
    _validate(contract, contract["examples"][0])


# ---------------------------------------------------------------- entry points
def test_fetch_equals_gather_mentions():
    a = to_contract_dict(fetch(_plan()))
    b = to_contract_dict(gather_mentions(_plan(), cache_mode="offline"))
    assert _strip(a) == _strip(b)


def test_string_input_is_wrapped_in_queryplan(contract):
    s = to_contract_dict(gather_mentions(GREAT_WALL_QUERY, cache_mode="offline"))
    p = to_contract_dict(fetch(_plan()))
    _validate(contract, s)
    assert s["input"] == {"kind": "claim_text", "raw": GREAT_WALL_QUERY, "claim_text": GREAT_WALL_QUERY, "claim_source": "user"}
    assert p["input"]["claim_source"] == "caller"
    assert s["mentions"] == p["mentions"] and s["searches"] == p["searches"]


def test_offline_in_plan_wins_over_default_kwarg():
    # gather_mentions(plan) defaults cache_mode="normal"; plan says offline -> must stay offline
    o = to_contract_dict(gather_mentions(QueryPlan(claim_text="some claim not in the cache", cache_mode="offline")))
    assert o["budget"]["live_calls"] == 0
    assert any(w.startswith("cache_miss") for w in o["warnings"])


def test_invalid_cache_mode_rejected():
    with pytest.raises(ValueError):
        gather_mentions(GREAT_WALL_QUERY, cache_mode="sometimes")


# ---------------------------------------------------------------- offline cache behaviour
def test_offline_cache_miss_is_warning_not_fabrication(contract):
    o = to_contract_dict(gather_mentions("85% of Facebook videos are watched without sound", cache_mode="offline"))
    _validate(contract, o)
    assert o["searches"] == [] and o["mentions"] == [] and o["origin_candidate"] is None
    assert sum(w.startswith("cache_miss") for w in o["warnings"]) == 3
    assert o["budget"] == {"live_calls": 0, "cache_hits": 0, "snapshot_calls_this_run": 0, "cost_dollars_original": 0.0}
    assert o["timeline"] == {"by_year": [], "by_month": [], "undated": 0}


def test_changed_settings_miss_the_cache():
    o = build_output(_plan(), cache_mode="offline", config=SearchConfig(num_results=6))
    assert o.searches == [] and o.mentions == []


def test_normal_mode_with_full_cache_makes_no_live_call(out):
    o = to_contract_dict(gather_mentions(QueryPlan(claim_text=GREAT_WALL_QUERY)))  # cache_mode normal
    assert o["budget"]["live_calls"] == 0 and o["budget"]["cache_hits"] == 3
    assert o["mentions"] == out["mentions"]


def test_tripwire_is_armed():
    with pytest.raises(AssertionError):
        socket.create_connection(("api.exa.ai", 443))
    import exa_py.api
    with pytest.raises(AssertionError):
        exa_py.api.Exa.request(None, "/search", {})


@pytest.fixture
def _clear_hits(no_network):
    yield
    no_network.clear()   # the armed-tripwire test fires it on purpose


test_tripwire_is_armed = pytest.mark.usefixtures("_clear_hits")(test_tripwire_is_armed)


# ---------------------------------------------------------------- data fidelity (nothing invented)
def test_searches_match_real_cache(out, raw_cache):
    assert [s["role"] for s in out["searches"]] == ["main", "recent_window", "origin_window"]
    for s in out["searches"]:
        key = s["cache_file"].rsplit("/", 1)[-1][: -len(".raw.json")]
        e = raw_cache[key]
        assert s["exa_request_id"] == e["raw"]["requestId"]
        assert s["cost_dollars"] == e["raw"]["costDollars"]["total"]
        assert s["num_results"] == len(e["raw"]["results"])
        assert s["served_from_cache"] is True
        assert (CACHE_DIR / (key + ".raw.json")).exists()
    assert out["budget"]["live_calls"] == 0
    assert out["budget"]["cost_dollars_original"] == pytest.approx(sum(e["raw"]["costDollars"]["total"] for e in raw_cache.values()))
    assert "snapshot_trial_left" not in out["budget"]


def test_mention_fields_come_from_exa_unchanged(out, raw_cache):
    raw_by_canon = {}
    for e in raw_cache.values():
        for r in e["raw"]["results"]:
            raw_by_canon.setdefault(canonicalize_url(r["url"]), r)
    assert len(out["mentions"]) == len(raw_by_canon) == 10
    for m in out["mentions"]:
        r = raw_by_canon[canonicalize_url(m["url"])]
        assert m["url"] == r["url"] and m["exa_id"] == r["id"]
        assert m["title"] == r.get("title")
        assert m["author"] == r.get("author")                 # None stays None
        assert m["published_date"] == r.get("publishedDate")


def test_null_authors_preserved(out):
    nulls = sorted(m["domain"] for m in out["mentions"] if m["author"] is None)
    assert nulls == ["artwaste.land", "brivience.com", "en.wikipedia.org", "john-howe.com"]


def test_dedupe_by_canonical_url_keeps_per_search_provenance(out, raw_cache):
    ids = [m["id"] for m in out["mentions"]]
    assert len(ids) == len(set(ids))
    sid_by_key = {s["cache_file"].rsplit("/", 1)[-1][: -len(".raw.json")]: s["id"] for s in out["searches"]}
    for m in out["mentions"]:
        expected = {}
        for key, e in raw_cache.items():
            for pos, r in enumerate(e["raw"]["results"], 1):
                if canonicalize_url(r["url"]) == canonicalize_url(m["url"]):
                    expected[sid_by_key[key]] = pos
        assert m["rank"] == expected and sorted(m["found_by"]) == sorted(expected)
    snopes = next(m for m in out["mentions"] if m["domain"] == "snopes.com")
    assert snopes["found_by"] == ["q1", "q3"]


def test_mentions_sorted_by_date_undated_last(out):
    dates = [m["published_date"] for m in out["mentions"]]
    dated = [d for d in dates if d]
    assert dated == sorted(dated) and dates[: len(dated)] == dated


def test_origin_candidate_never_claims_proven_origin(out):
    assert out["origin_candidate"] is None            # claim has no figure -> contract heuristic does not apply
    assert any("origin_candidate is null" in w and "NOT a proven origin" in w for w in out["warnings"])
    assert all(m["names_origin_domain"] is False for m in out["mentions"])
    assert all(m["claim_figure_match"] is None for m in out["mentions"])
    text = json.dumps(out).lower()
    for phrase in ("proven origin\"", "copied from", "is the origin", "original source:"):
        assert phrase not in text


def test_snapshot_not_run_and_not_faked(contract):
    o = to_contract_dict(fetch(_plan(roles=["main", "recent_window", "origin_window", "synthesis", "snapshot_search"],
                                     snapshot_as_of="2026-10-25T00:00:00Z")))
    _validate(contract, o)
    assert o["snapshot"] == {"enabled": False, "as_of": "2026-10-25T00:00:00Z", "status": "off"}
    assert {s["role"] for s in o["searches"]} == {"main", "recent_window", "origin_window"}
    assert all(m["snapshot_version_date"] is None for m in o["mentions"])
    assert o["budget"]["snapshot_calls_this_run"] == 0
    assert any("role synthesis requested but not run" in w for w in o["warnings"])
    assert any("role snapshot_search requested but not run" in w for w in o["warnings"])
    assert "exa_synthesis" not in o


def test_role_subset_runs_only_those_roles():
    o = to_contract_dict(fetch(_plan(roles=["origin_window"])))
    assert [s["id"] for s in o["searches"]] == ["q3"]
    assert all(m["found_by"] == ["q3"] for m in o["mentions"])


def test_timeline_counts_only_dated(out):
    yrs = {b["period"]: b["count"] for b in out["timeline"]["by_year"]}
    assert sum(yrs.values()) + out["timeline"]["undated"] == len(out["mentions"])
    assert yrs["2026"] == 5


# ---------------------------------------------------------------- example export + CLI
def test_example_export_matches_current_output(contract):
    """The committed example was written by the CLI (string input, offline)."""
    saved = json.loads(EXAMPLE_OUTPUT.read_text(encoding="utf-8"))
    _validate(contract, saved)
    now = to_contract_dict(gather_mentions(GREAT_WALL_QUERY, cache_mode="offline"))
    assert _strip(saved) == _strip(now)


def test_cli_offline(tmp_path, contract):
    from exa_layer.cli import main
    p = tmp_path / "o.json"
    assert main([GREAT_WALL_QUERY, "--mode", "offline", "--out", str(p)]) == 0
    _validate(contract, json.loads(p.read_text(encoding="utf-8")))


# ---------------------------------------------------------------- local helpers
def test_helpers():
    assert mention_id("https://www.snopes.com/fact-check/great-wall-from-moon/") == mention_id("https://snopes.com/fact-check/great-wall-from-moon")
    assert mention_id("https://a.com/x").startswith("m_") and len(mention_id("https://a.com/x")) == 12
    assert date_quality("http://kenvietblog.blogspot.com/2016/05/x.html", "2026-11-15T15:11:00.000Z") == "suspect_url_year_mismatch"
    assert date_quality("https://a.com/2016/05/x", "2016-05-17T00:00:00.000Z") == "ok"
    assert date_quality("https://a.com/x", None) == "missing"
    assert figures_in(["85 percent", "as much as 85% and 12.5 %"]) == [12.5, 85]
    assert platform_of("linkedin.com") == "linkedin" and platform_of("www.youtube.com".removeprefix("www.")) == "youtube"
    assert platform_of("snopes.com") == "web"
