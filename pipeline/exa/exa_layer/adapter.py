"""Adapter: genealogy_exa (the Data engineer's existing Exa layer) -> exa_layer_contract.json v0.1.

What it does
------------
* Maps QueryPlan roles to genealogy_exa searches:
    main          -> q1, unfiltered search
    recent_window -> q2, search with start_published_date (default 2023-01-01)
    origin_window -> q3, search with end_published_date   (default 2015-01-01)
  synthesis / snapshot_search / seed are NOT run by this adapter (no data on the
  current plan); each one requested produces a warning instead of fake output.
* Runs them through genealogy_exa.GenealogyExa, reading the cache under
  data/cache/exa/genealogy_exa/ (override with EXA_LAYER_CACHE_DIR).
* Merges results into one mention per canonical URL (genealogy_exa.urls.canonicalize_url),
  keeping per-search provenance in found_by / rank.
* Fills every other field only from real cached Exa data or from documented local
  computation. Anything that cannot be known is null/empty and gets a warning.
  No relationship between sources (who copied whom, proven origin) is ever asserted.

cache_mode
----------
  "offline"               cache only. A missing response becomes a warning, never a live call.
  "normal" / "cache_first" cache first; a miss makes a live call (capped by max_live_calls).
  "live"                  refresh: always a live call (capped by max_live_calls).
If either the cache_mode argument or plan.cache_mode is "offline", offline wins.

The default search settings (SearchConfig) are the ones the real cache was recorded
with. Changing any of them changes the cache key, so offline mode will report a cache miss.
"""
from __future__ import annotations

import hashlib
import os
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from genealogy_exa import CacheMiss, GenealogyExa
from genealogy_exa.urls import canonicalize_url, domain_of

from exa_layer.stubs import ExaLayerOutput, QueryPlan

SCHEMA_VERSION = "0.1"
EXA_PROJECT_DIR = Path(__file__).resolve().parents[1]          # pipeline/exa
REPO_ROOT = Path(__file__).resolve().parents[3]                # repo root
DEFAULT_CACHE_DIR = Path(
    os.environ.get("EXA_CACHE_DIR")
    or os.environ.get("EXA_LAYER_CACHE_DIR")
    or str(REPO_ROOT / "data" / "cache" / "exa" / "replay"),
)

ROLE_IDS = {"main": "q1", "recent_window": "q2", "origin_window": "q3", "synthesis": "q4", "snapshot_search": "qs", "seed": "s0"}
RUNNABLE_ROLES = ("main", "recent_window", "origin_window")
VALID_CACHE_MODES = {"normal", "cache_first", "offline", "live"}

PLATFORM_DOMAINS = {
    "linkedin.com": "linkedin", "x.com": "x", "twitter.com": "x", "reddit.com": "reddit",
    "facebook.com": "facebook", "fb.com": "facebook", "youtube.com": "youtube", "youtu.be": "youtube",
    "instagram.com": "instagram", "tiktok.com": "tiktok", "threads.net": "threads", "threads.com": "threads",
    "bsky.app": "bluesky", "news.ycombinator.com": "hackernews",
}
_FIGURE_RE = re.compile(r"(\d+(?:\.\d+)?)\s*(?:%|percent\b)", re.IGNORECASE)
_URL_YEAR_RE = re.compile(r"/((?:19|20)\d{2})/")


@dataclass
class SearchConfig:
    """Search settings. Defaults = the settings the real genealogy_exa cache was recorded with."""

    num_results: int = 5
    text_max_characters: int = 4000
    highlights: bool = True
    origin_window_end: str = "2015-01-01"     # origin_window: end_published_date
    recent_window_start: str = "2023-01-01"   # recent_window: start_published_date
    max_live_calls: int = 5                   # only relevant outside offline mode


# --------------------------------------------------------------------------- helpers
def _now_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S+00:00")


def mention_id(url: str) -> str:
    return "m_" + hashlib.sha1(canonicalize_url(url).encode("utf-8")).hexdigest()[:10]


def platform_of(domain: str) -> str:
    for d, p in PLATFORM_DOMAINS.items():
        if domain == d or domain.endswith("." + d):
            return p
    return "web"


def date_quality(url: str, published_date: Optional[str]) -> str:
    if not published_date:
        return "missing"
    m = _URL_YEAR_RE.search(url)
    if m:
        try:
            if abs(int(published_date[:4]) - int(m.group(1))) >= 2:
                return "suspect_url_year_mismatch"
        except ValueError:
            pass
    return "ok"


def figures_in(texts: List[str]) -> List[float]:
    vals = set()
    for t in texts:
        for m in _FIGURE_RE.finditer(t or ""):
            v = float(m.group(1))
            vals.add(int(v) if v.is_integer() else v)
    return sorted(vals)


def make_snippet(highlights: List[str]) -> Optional[str]:
    if not highlights:
        return None
    s = re.sub(r"(^|\s)#{1,6}\s+", r"\1", highlights[0])
    s = re.sub(r"\s+", " ", s).strip()
    return s[:300] or None


def _rel_to_project(p: Path) -> str:
    try:
        return os.path.relpath(p, EXA_PROJECT_DIR).replace(os.sep, "/")
    except ValueError:  # different drive on Windows
        return str(p)


def resolve_cache_mode(plan: QueryPlan, cache_mode: str) -> str:
    for m in (cache_mode, plan.cache_mode):
        if m not in VALID_CACHE_MODES:
            raise ValueError("cache_mode must be one of %s, got %r" % (sorted(VALID_CACHE_MODES), m))
    if "offline" in (cache_mode, plan.cache_mode):
        return "offline"
    if "live" in (cache_mode, plan.cache_mode):
        return "live"
    return "normal"


# --------------------------------------------------------------------------- core
def _role_kwargs(role: str, cfg: SearchConfig) -> Dict[str, Any]:
    kw: Dict[str, Any] = dict(num_results=cfg.num_results, text=True,
                              text_max_characters=cfg.text_max_characters, highlights=cfg.highlights)
    if role == "recent_window":
        kw["start_published_date"] = cfg.recent_window_start
    elif role == "origin_window":
        kw["end_published_date"] = cfg.origin_window_end
    return kw


def _run_search(query: str, role: str, mode: str, cfg: SearchConfig, cache_dir: Path,
                live_state: Dict[str, int], warnings: List[str]):
    """Returns (FetchResult | None, served_from_cache)."""
    kw = _role_kwargs(role, cfg)
    if mode != "live":
        try:
            return GenealogyExa(cache_dir=cache_dir, offline=True).search(query, **kw), True
        except CacheMiss:
            if mode == "offline":
                warnings.append("cache_miss: role %s (%s) has no cached response for this query and settings in %s; "
                                "offline mode makes no live call, so this search was skipped"
                                % (role, ROLE_IDS[role], _rel_to_project(cache_dir)))
                return None, False
    if live_state["live_calls"] >= cfg.max_live_calls:
        warnings.append("max_live_calls (%d) reached: role %s skipped" % (cfg.max_live_calls, role))
        return None, False
    try:
        live_state["live_calls"] += 1
        res = GenealogyExa(cache_dir=cache_dir, offline=False).search(query, refresh=(mode == "live"), **kw)
        return res, res.cache_hit
    except Exception as exc:  # missing key, HTTP error, etc. Reported, not hidden.
        warnings.append("live search for role %s failed: %s: %s" % (role, type(exc).__name__, exc))
        return None, False


def build_output(plan: QueryPlan | str, *, cache_mode: str = "normal", claim_source: Optional[str] = None,
                 config: Optional[SearchConfig] = None, cache_dir: Optional[Path | str] = None) -> ExaLayerOutput:
    """Implementation behind exa_layer.gather_mentions()."""
    if isinstance(plan, str):
        plan = QueryPlan(claim_text=plan)
        claim_source = claim_source or "user"
    claim_source = claim_source or "caller"
    cfg = config or SearchConfig()
    cache_dir = Path(cache_dir or os.environ.get("EXA_LAYER_CACHE_DIR") or DEFAULT_CACHE_DIR)
    mode = resolve_cache_mode(plan, cache_mode)
    query = plan.claim_text
    warnings: List[str] = []
    live_state = {"live_calls": 0}

    # ---- searches
    searches: List[Dict[str, Any]] = []
    results_by_search: List[Tuple[str, Any]] = []
    cost_original = 0.0
    cache_hits = 0
    seen_roles = set()
    for role in plan.roles:
        if role in seen_roles:
            continue
        seen_roles.add(role)
        if role not in ROLE_IDS:
            warnings.append("unknown role %r in QueryPlan.roles ignored" % role)
            continue
        if role not in RUNNABLE_ROLES:
            reason = {
                "synthesis": "Exa synthesis (outputSchema/decisions) is not implemented in genealogy_exa and no cached synthesis response exists",
                "snapshot_search": "Snapshot is not on the current Exa plan (Starter); no Snapshot call was made",
                "seed": "seed applies only to URL inputs; QueryPlan carries claim text",
            }[role]
            warnings.append("role %s requested but not run: %s. No data produced for it." % (role, reason))
            continue
        res, from_cache = _run_search(query, role, mode, cfg, cache_dir, live_state, warnings)
        if res is None:
            continue
        sid = ROLE_IDS[role]
        cache_hits += 1 if from_cache else 0
        total = (res.cost_dollars or {}).get("total")
        if isinstance(total, (int, float)):
            cost_original += float(total)
        body = res.request_body or {}
        params = {"role": role}
        params.update({k: v for k, v in body.items() if k != "query"})
        searches.append({
            "id": sid, "role": role, "endpoint": "/search",
            "type": body.get("type"),
            "params": params,
            "num_results_requested": body.get("numResults", cfg.num_results),
            "num_results": len(res.records),
            "http_status": 200,
            "cost_dollars": total if isinstance(total, (int, float)) else None,
            "exa_request_id": res.request_id,
            "served_from_cache": bool(from_cache),
            "cache_file": _rel_to_project(cache_dir / (res.cache_key + ".raw.json")),
        })
        results_by_search.append((sid, res))

    # ---- mentions (one per canonical URL, first search in role order wins for page fields)
    claim_figs = figures_in([query])
    by_id: Dict[str, Dict[str, Any]] = {}
    order = {"q1": 0, "q2": 1, "q3": 2}
    for sid, res in sorted(results_by_search, key=lambda t: order.get(t[0], 9)):
        for pos, rec in enumerate(res.records, start=1):
            mid = mention_id(rec.url)
            m = by_id.get(mid)
            if m is None:
                figs = figures_in(rec.highlights)
                m = by_id[mid] = {
                    "id": mid, "url": rec.url, "exa_id": rec.id, "domain": domain_of(rec.url),
                    "platform": platform_of(domain_of(rec.url)), "title": rec.title, "author": rec.author,
                    "published_date": rec.published_date,
                    "date_quality": date_quality(rec.url, rec.published_date),
                    "highlights": list(rec.highlights), "snippet": make_snippet(rec.highlights),
                    "found_by": [], "rank": {}, "snapshot_version_date": None, "is_seed": False,
                    "figures": figs,
                    "claim_figure_match": (any(f in figs for f in claim_figs) if claim_figs else None),
                    "names_origin_domain": False,
                }
            if sid not in m["found_by"]:
                m["found_by"].append(sid)
                m["rank"][sid] = pos
    for m in by_id.values():
        m["found_by"].sort(key=lambda s: order.get(s, 9))
    mentions = sorted(by_id.values(), key=lambda m: (m["published_date"] is None, m["published_date"] or "", m["id"]))

    # ---- origin_candidate (contract heuristic: earliest well-dated mention with the claim's figure)
    origin_candidate = None
    if not claim_figs:
        dated = [m for m in mentions if m["date_quality"] == "ok"]
        note = ""
        if dated:
            note = (" Earliest published_date observed among these results: %s (%s). That is only the earliest date Exa "
                    "estimated in this small result set, NOT a proven origin." % (dated[0]["published_date"][:10], dated[0]["domain"]))
        warnings.append("origin_candidate is null: the contract defines it as the earliest well-dated mention containing "
                        "the claim's figure, and this claim has no figure, so the heuristic does not apply." + note)
    else:
        pool = [m for m in mentions if m["date_quality"] == "ok" and m["claim_figure_match"] is True]
        if pool:
            oc = pool[0]
            origin_candidate = {
                "mention_id": oc["id"],
                "basis": "earliest mention with date_quality=ok and claim_figure_match=true among %d mentions "
                         "(published_date %s). Heuristic; not proof of origin." % (len(mentions), oc["published_date"]),
                "confidence": "heuristic",
            }
            label = oc["domain"].split(".")[-2] if "." in oc["domain"] else oc["domain"]
            for m in mentions:
                if m["id"] != oc["id"]:
                    m["names_origin_domain"] = any(label.lower() in (h or "").lower() for h in m["highlights"])
            warnings.append("origin_candidate is an earliest-observed heuristic over %d results, not a proven origin; "
                            "no copying or citation relationship between sources is asserted." % len(mentions))
        else:
            warnings.append("origin_candidate is null: no well-dated mention contains the claim's figure.")
    if origin_candidate is None and mentions:
        warnings.append("names_origin_domain is false on every mention because there is no origin_candidate to look for; "
                        "false here means 'not computed', not 'checked and absent'.")

    # ---- timeline (dated, non-suspect mentions only)
    by_year: Dict[str, int] = {}
    by_month: Dict[str, int] = {}
    for m in mentions:
        if m["date_quality"] == "ok":
            by_year[m["published_date"][:4]] = by_year.get(m["published_date"][:4], 0) + 1
            by_month[m["published_date"][:7]] = by_month.get(m["published_date"][:7], 0) + 1
    suspect = sum(1 for m in mentions if m["date_quality"] == "suspect_url_year_mismatch")
    timeline = {
        "by_year": [{"period": k, "count": v} for k, v in sorted(by_year.items())],
        "by_month": [{"period": k, "count": v} for k, v in sorted(by_month.items())],
        "undated": sum(1 for m in mentions if m["date_quality"] == "missing"),
    }
    if suspect:
        warnings.append("%d mention(s) with date_quality=suspect_url_year_mismatch left out of the timeline" % suspect)

    # ---- snapshot
    snapshot_requested = plan.snapshot_as_of is not None or "snapshot_search" in plan.roles
    snapshot = {"enabled": False, "as_of": plan.snapshot_as_of, "status": "off"}
    if snapshot_requested:
        warnings.append("snapshot requested (as_of=%s) but disabled in this adapter: the current Exa plan has no Snapshot. "
                        "No Snapshot call was made; status 'off'." % plan.snapshot_as_of)

    # ---- data-quality warnings that hold for every run of this adapter
    if mentions:
        if cfg.highlights:
            warnings.append("highlights are Exa's default highlights (genealogy_exa sends highlights=true, no highlights.query, "
                            "no maxCharacters), not the claim-targeted 300-char passages the contract description assumes; "
                            "some are several thousand characters. snippet is the first highlight cut to 300 chars.")
        warnings.append("page text (up to %d chars per result) is not in mentions because the contract's mention object has no "
                        "text field; it is in the genealogy_exa records next to each searches[].cache_file (*.records.json)."
                        % cfg.text_max_characters)
        warnings.append("published_date is Exa's page-parsed estimate. found_by/rank only say which search returned a page; "
                        "they do not imply any relationship between sources.")
        n_null = sum(1 for m in mentions if m["author"] is None)
        if n_null:
            warnings.append("author is null on %d of %d mentions (Exa returned none)." % (n_null, len(mentions)))
        for m in mentions:
            if m["domain"].endswith("wikipedia.org") and "oldid=" in m["url"]:
                warnings.append("%s is a Wikipedia revision URL; its published_date (%s) may reflect article creation, "
                                "not when that revision or any claim in it was written." % (m["id"], m["published_date"]))
    if searches:
        warnings.append("searches[].http_status=200 is inferred: genealogy_exa caches only successful responses "
                        "(exa-py raises on non-2xx); the status code itself is not stored in the cache.")
        warnings.append("searches[].cache_file uses genealogy_exa's cache key (sha256 of endpoint + exa-py kwargs), "
                        "not a hash of the HTTP request body.")
    if mode == "offline" and not searches:
        warnings.append("offline mode returned no searches: nothing in the cache matches this query. "
                        "No results were fabricated.")
    warnings.append("budget.snapshot_trial_left omitted: the current plan has no Snapshot trial, so there is no real value.")
    warnings.append("exa_synthesis omitted: synthesis is not run by this adapter.")

    budget = {
        "live_calls": live_state["live_calls"],
        "cache_hits": cache_hits,
        "snapshot_calls_this_run": 0,
        "cost_dollars_original": round(cost_original, 6),
    }

    provenance = {
        "mentions[].url|title|author|published_date|highlights": "exa: /search results[] via genealogy_exa ProvenanceRecord (author and date can be null; date is an estimate)",
        "mentions[].exa_id": "exa: results[].id",
        "mentions[].id": "local: 'm_' + sha1(genealogy_exa.urls.canonicalize_url(url))[:10]",
        "mentions[].domain|platform": "local: hostname without www; PLATFORM_DOMAINS table in exa_layer/adapter.py",
        "mentions[].snippet": "local: first highlight, heading marks stripped, whitespace collapsed, 300 chars",
        "mentions[].found_by|rank": "local: which search returned the url and its 1-based position",
        "mentions[].date_quality": "local: null date -> missing; /YYYY/ url segment 2+ years from published_date -> suspect_url_year_mismatch",
        "mentions[].figures|claim_figure_match": "local regex over highlights / claim text (claim_figure_match null when the claim has no figure)",
        "mentions[].names_origin_domain": "local heuristic: highlights mention the origin candidate's site name; false when there is no origin_candidate",
        "mentions[].snapshot_version_date|is_seed": "local: null/false (no Snapshot, no seed URL in this adapter)",
        "origin_candidate": "local heuristic: earliest well-dated mention containing the claim figure; null when the claim has no figure. Not proof of origin.",
        "searches[].cost_dollars|exa_request_id": "exa: costDollars.total and requestId stored in the cached raw response",
        "searches[].params": "exa-py request body as cached (camelCase), plus role",
        "searches[].type": "the request did not set type (null); Exa's resolvedSearchType is in the cached raw response",
        "timeline": "local: counts of mentions[].published_date with date_quality=ok by year and month",
        "budget.cost_dollars_original": "exa: sum of costDollars.total of the searches used (what they cost when first made; a cached replay costs $0)",
        "credibility": "NOT provided by Exa. Compute downstream.",
    }

    out = ExaLayerOutput(
        schema_version=SCHEMA_VERSION, generated_at=_now_utc(),
        input={"kind": "claim_text", "raw": plan.claim_text, "claim_text": plan.claim_text, "claim_source": claim_source},
        seed_page=None, searches=searches, snapshot=snapshot, mentions=mentions,
        origin_candidate=origin_candidate, timeline=timeline, budget=budget, warnings=warnings, provenance=provenance,
    )
    return out


def to_contract_dict(out: ExaLayerOutput) -> Dict[str, Any]:
    """Dict ready for json.dump / jsonschema validation (seed_page kept as explicit null)."""
    return out.model_dump(mode="json")
