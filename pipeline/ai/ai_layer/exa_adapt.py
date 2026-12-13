"""Map raw Exa search results into exa_layer_contract.json v0.1.

The contract has no credibility field. `score` stays on the raw result and
is not copied onto a mention. Mention ids match the Data rule: `m_` plus the
first 10 hex chars of sha1(host-without-www + path-without-trailing-slash).
"""

from __future__ import annotations

import hashlib
import re
from datetime import datetime, timezone
from typing import Any
from urllib.parse import urlparse

from ai_layer.claim_relevance import MIN_ORIGIN_RELEVANCE, mention_relevance
from ai_layer.models import QueryPlan, SearchCall

_FIGURE = re.compile(r"(\d+(?:\.\d+)?)\s*(?:%|percent\b)", re.IGNORECASE)
_URL_YEAR = re.compile(r"/((?:19|20)\d{2})/")
_PLATFORM_HOSTS = (
    ("linkedin.com", "linkedin"),
    ("twitter.com", "x"),
    ("x.com", "x"),
    ("reddit.com", "reddit"),
    ("facebook.com", "facebook"),
    ("youtube.com", "youtube"),
    ("youtu.be", "youtube"),
    ("instagram.com", "instagram"),
    ("tiktok.com", "tiktok"),
    ("threads.net", "threads"),
    ("bsky.app", "bluesky"),
    ("news.ycombinator.com", "hackernews"),
)


def mention_id(url: str) -> str:
    parsed = urlparse(url.strip())
    host = (parsed.hostname or "").lower().removeprefix("www.")
    path = parsed.path.rstrip("/")
    key = f"{host}{path}"
    return "m_" + hashlib.sha1(key.encode()).hexdigest()[:10]


def domain_of(url: str) -> str:
    parsed = urlparse(url.strip())
    return (parsed.hostname or "").lower().removeprefix("www.")


def platform_of(url: str) -> str:
    host = domain_of(url)
    for suffix, name in _PLATFORM_HOSTS:
        if host == suffix or host.endswith("." + suffix):
            return name
    return "web"


def date_quality(url: str, published: str | None) -> str:
    if not published:
        return "missing"
    years = [int(year) for year in _URL_YEAR.findall(url)]
    if not years:
        return "ok"
    try:
        published_year = int(str(published)[:4])
    except ValueError:
        return "ok"
    if any(abs(year - published_year) >= 2 for year in years):
        return "suspect_url_year_mismatch"
    return "ok"


def _highlights(result: dict[str, Any]) -> list[str]:
    raw = result.get("highlights") or []
    if isinstance(raw, str):
        raw = [raw]
    highlights = [str(part).strip() for part in raw if str(part).strip()]
    if highlights:
        return highlights
    for key in ("text", "summary"):
        value = result.get(key)
        if isinstance(value, str) and value.strip():
            return [value.strip()]
    return []


def _snippet(highlights: list[str]) -> str | None:
    if not highlights:
        return None
    text = re.sub(r"^#+\s*", "", highlights[0], flags=re.MULTILINE)
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        return None
    return text[:300]


def _figures(highlights: list[str]) -> list[float]:
    found: list[float] = []
    seen: set[float] = set()
    for highlight in highlights:
        for match in _FIGURE.finditer(highlight):
            value = float(match.group(1))
            if value in seen:
                continue
            seen.add(value)
            found.append(int(value) if value.is_integer() else value)
    return found


def _claim_figures(claim: str) -> list[float]:
    return _figures([claim])


def _blank_mention(result: dict[str, Any], claim_figures: list[float]) -> dict[str, Any]:
    url = str(result.get("url") or "")
    highlights = _highlights(result)
    published = result.get("publishedDate")
    published_text = str(published) if published else None
    figures = _figures(highlights)
    if not claim_figures:
        figure_match: bool | None = None
    else:
        figure_match = any(figure in figures for figure in claim_figures)
    return {
        "id": mention_id(url),
        "url": url,
        "exa_id": result.get("id") or url,
        "domain": domain_of(url),
        "platform": platform_of(url),
        "title": result.get("title"),
        "author": result.get("author"),
        "published_date": published_text,
        "date_quality": date_quality(url, published_text),
        "highlights": highlights,
        "snippet": _snippet(highlights),
        "found_by": [],
        "rank": {},
        "snapshot_version_date": None,
        "is_seed": False,
        "figures": figures,
        "claim_figure_match": figure_match,
        "names_origin_domain": False,
    }


def _origin_candidate(mentions: list[dict[str, Any]], claim: str) -> dict[str, Any] | None:
    claim_figures = _claim_figures(claim)
    dated: list[dict[str, Any]] = []
    for mention in mentions:
        if mention.get("date_quality") != "ok" or not mention.get("published_date"):
            continue
        if claim_figures and mention.get("claim_figure_match") is False:
            continue
        if mention_relevance(mention, claim) < MIN_ORIGIN_RELEVANCE:
            continue
        dated.append(mention)
    if not dated:
        return None
    dated.sort(key=lambda mention: (str(mention["published_date"]), str(mention["id"])))
    earliest = dated[0]
    return {
        "mention_id": earliest["id"],
        "basis": "earliest well-dated mention with enough overlap to the traced claim",
        "confidence": "heuristic",
    }


def _mark_origin_names(mentions: list[dict[str, Any]], origin: dict[str, Any] | None) -> None:
    if not origin:
        return
    origin_mention = next((item for item in mentions if item["id"] == origin["mention_id"]), None)
    if origin_mention is None:
        return
    label = str(origin_mention.get("domain") or "").split(".")[0]
    if len(label) < 4:
        return
    for mention in mentions:
        if mention["id"] == origin_mention["id"]:
            mention["names_origin_domain"] = False
            continue
        blob = " ".join(mention.get("highlights") or []).lower()
        mention["names_origin_domain"] = label in blob


def _timeline(mentions: list[dict[str, Any]]) -> dict[str, Any]:
    by_year: dict[str, int] = {}
    by_month: dict[str, int] = {}
    undated = 0
    for mention in mentions:
        published = mention.get("published_date")
        if not published or mention.get("date_quality") == "missing":
            undated += 1
            continue
        text = str(published)
        year = text[:4]
        month = text[:7]
        if len(year) == 4 and year.isdigit():
            by_year[year] = by_year.get(year, 0) + 1
        if len(month) == 7:
            by_month[month] = by_month.get(month, 0) + 1
    return {
        "by_year": [{"period": period, "count": by_year[period]} for period in sorted(by_year)],
        "by_month": [{"period": period, "count": by_month[period]} for period in sorted(by_month)],
        "undated": undated,
    }


def _search_record(call: SearchCall, response: dict[str, Any], *, mock: bool) -> dict[str, Any]:
    cost = (response.get("costDollars") or {}).get("total")
    try:
        cost_value = None if cost is None else float(cost)
    except (TypeError, ValueError):
        cost_value = None
    if mock:
        cost_value = 0
    params: dict[str, Any] = {
        "query": call.query,
        "numResults": call.num_results,
        "type": call.search_type,
    }
    if call.start_published_date:
        params["startPublishedDate"] = call.start_published_date
    if call.end_published_date:
        params["endPublishedDate"] = call.end_published_date
    return {
        "id": call.id,
        "role": call.role,
        "endpoint": "/search",
        "type": call.search_type,
        "params": params,
        "num_results_requested": call.num_results,
        "num_results": len(response.get("results") or []),
        "http_status": 200,
        "cost_dollars": cost_value,
        "exa_request_id": response.get("requestId"),
        "served_from_cache": mock,
        "cache_file": "ai_layer/fixtures/exa_search_d1.json" if mock else "live",
    }


def to_exa_export(
    plan: QueryPlan,
    batches: list[tuple[SearchCall, dict[str, Any]]],
    *,
    mock: bool,
    warnings: list[str] | None = None,
) -> dict[str, Any]:
    """Merge one response per query-plan call into a contract document."""
    claim = plan.claim_text or ""
    claim_figures = _claim_figures(claim)
    merged: dict[str, dict[str, Any]] = {}
    order: list[str] = []
    saw_score = False
    for call, response in batches:
        for index, result in enumerate(response.get("results") or [], start=1):
            if not isinstance(result, dict):
                continue
            url = str(result.get("url") or "")
            if not url:
                continue
            if result.get("score") is not None:
                saw_score = True
            mid = mention_id(url)
            if mid not in merged:
                merged[mid] = _blank_mention(result, claim_figures)
                order.append(mid)
            mention = merged[mid]
            if call.id not in mention["found_by"]:
                mention["found_by"].append(call.id)
            mention["rank"][call.id] = index

    mentions = [merged[mid] for mid in order]
    origin = _origin_candidate(mentions, claim)
    _mark_origin_names(mentions, origin)
    mentions.sort(
        key=lambda mention: (
            mention.get("published_date") in {None, ""},
            str(mention.get("published_date") or ""),
            str(mention["id"]),
        )
    )

    note = list(warnings or [])
    if saw_score:
        note.append(
            "Raw Exa results included score. It is not stored on mentions. "
            "The contract has no credibility field."
        )
    snapshot_as_of = plan.snapshot_as_of
    if snapshot_as_of:
        snapshot = {
            "enabled": True,
            "as_of": snapshot_as_of,
            "status": "error:MOCK_NO_SNAPSHOT" if mock else "off",
        }
    else:
        snapshot = {"enabled": False, "as_of": None, "status": "off"}

    cost_sum = 0.0
    for _call, response in batches:
        total = (response.get("costDollars") or {}).get("total") or 0
        try:
            cost_sum += float(total)
        except (TypeError, ValueError):
            continue

    return {
        "schema_version": "0.1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "input": {
            "kind": plan.input_kind,
            "raw": plan.raw,
            "claim_text": plan.claim_text,
            "claim_source": "user",
        },
        "seed_page": None,
        "searches": [_search_record(call, response, mock=mock) for call, response in batches],
        "snapshot": snapshot,
        "mentions": mentions,
        "origin_candidate": origin,
        "timeline": _timeline(mentions),
        "budget": {
            "live_calls": 0 if mock else len(batches),
            "cache_hits": len(batches) if mock else 0,
            "snapshot_calls_this_run": 0,
            "snapshot_trial_left": 100,
            "cost_dollars_original": 0 if mock else cost_sum,
        },
        "warnings": note,
        "provenance": {
            "mentions[].url": "exa",
            "mentions[].title": "exa",
            "mentions[].author": "exa",
            "mentions[].published_date": "exa",
            "mentions[].highlights": "exa",
            "mentions[].id": "local",
            "mentions[].figures": "local",
            "mentions[].claim_figure_match": "local",
            "mentions[].names_origin_domain": "local",
            "mentions[].rank": "local",
            "origin_candidate": "local",
        },
    }
