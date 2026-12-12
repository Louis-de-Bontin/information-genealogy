"""Turn a user claim or URL into the Exa calls the Data engineer runs."""

from __future__ import annotations

import re
from urllib.parse import urlparse

from ai_layer.models import CacheMode, InputKind, QueryFrom, QueryPlan, SearchCall, UserInput

# Ezra's D1 cache uses this window: about five months before 12 Dec 2026.
RECENT_WINDOW_START = "2026-07-16T00:00:00Z"
DEMO_CLAIM = "85% of Facebook videos are watched without sound"
MARIO_STATUS_PATH = "/MarioNawfal/status/2124677596520518112"
MARIO_CLAIM = (
    "Trump was warned at least twice about Alice Huang's alleged Chinese intelligence ties "
    "while Jensen Huang ran Nvidia, and chose not to intervene."
)
# End of the first year that had 3+ figure hits in the D1 cache (2016).
D1_ORIGIN_END = "2016-12-31T23:59:59Z"

_SOCIAL_BASES = (
    "x.com",
    "twitter.com",
    "linkedin.com",
    "facebook.com",
    "instagram.com",
    "tiktok.com",
    "reddit.com",
    "youtube.com",
    "youtu.be",
    "threads.net",
    "bsky.app",
)


def _norm_claim(text: str) -> str:
    collapsed = re.sub(r"\bpercent\b", "%", text.lower())
    collapsed = re.sub(r"\s+%", "%", collapsed)
    return " ".join(collapsed.split())


def _host(raw: str) -> str | None:
    parsed = urlparse(raw.strip())
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        return None
    host = parsed.netloc.lower().split(":")[0]
    if host.startswith("www."):
        host = host[4:]
    return host


def _is_host(host: str, base: str) -> bool:
    return host == base or host.endswith("." + base)


def _is_social(host: str) -> bool:
    return any(_is_host(host, base) for base in _SOCIAL_BASES)


def _is_x(host: str) -> bool:
    return _is_host(host, "x.com") or _is_host(host, "twitter.com")


def _is_mario(raw: str) -> bool:
    parsed = urlparse(raw.strip())
    host = (parsed.hostname or "").lower().removeprefix("www.")
    if host not in {"x.com", "twitter.com"}:
        return False
    return parsed.path.rstrip("/") == MARIO_STATUS_PATH


def _kind_for(raw: str) -> InputKind:
    host = _host(raw)
    if host is None:
        return "claim_text"
    if _is_social(host):
        return "social_post_url"
    return "article_url"


def _is_demo_claim(claim_text: str) -> bool:
    return _norm_claim(claim_text) == _norm_claim(DEMO_CLAIM)


def query_plan(
    user_input: UserInput | str,
    *,
    cache_mode: str = "normal",
    include_synthesis: bool = False,
    snapshot_as_of: str | None = None,
) -> QueryPlan:
    """Build the Exa query plan for one user claim or URL.

    Does not call Exa. The Data engineer runs `calls` in order.
    Pass cache_mode='offline' for the pitch so Data replays the cache.
    """
    if isinstance(user_input, str):
        raw = user_input.strip()
    else:
        raw = user_input.raw.strip()

    if cache_mode not in {"normal", "offline"}:
        raise ValueError("cache_mode must be 'normal' or 'offline'")
    mode: CacheMode = "offline" if cache_mode == "offline" else "normal"

    kind = _kind_for(raw)
    host = _host(raw)
    warnings: list[str] = []

    if host is not None and _is_x(host) and not _is_mario(raw):
        warnings.append(
            "x.com posts return SOURCE_NOT_AVAILABLE from Exa. "
            "Ask the user to paste the claim text. No search calls were planned."
        )
        return QueryPlan(
            claim_text=raw,
            raw=raw,
            input_kind="social_post_url",
            roles=[],
            calls=[],
            highlights_query=raw,
            snapshot_as_of=snapshot_as_of,
            cache_mode=mode,
            warnings=warnings,
        )

    input_kind = kind
    claim_text = raw
    if _is_mario(raw):
        warnings.append(
            "Exa cannot fetch this x.com post. Searches use the claim stated in the post."
        )
        claim_text = MARIO_CLAIM
        kind = "claim_text"
        input_kind = "social_post_url"
    query_from: QueryFrom = "claim_text"
    calls: list[SearchCall] = []

    if kind != "claim_text":
        query_from = "seed_claim_core"
        warnings.append(
            "Run the seed call first. Use seed_page.claim_core as the search query "
            "for every later call (query_from is seed_claim_core)."
        )
        calls.append(
            SearchCall(
                id="q0",
                role="seed",
                query=raw,
                search_type="auto",
                num_results=1,
                query_from="claim_text",
            )
        )

    demo = kind == "claim_text" and _is_demo_claim(claim_text)
    if demo:
        # Ezra's cache key is this exact sentence.
        claim_text = DEMO_CLAIM
    main_results = 100 if demo else 50
    origin_end = D1_ORIGIN_END if demo else None
    origin_strategy = None if demo else "first_year_with_3_figure_hits"
    search_query = "" if query_from == "seed_claim_core" else claim_text

    calls.append(
        SearchCall(
            id="q1",
            role="main",
            query=search_query,
            search_type="auto",
            num_results=main_results,
            query_from=query_from,
        )
    )
    calls.append(
        SearchCall(
            id="q2",
            role="recent_window",
            query=search_query,
            search_type="auto",
            num_results=25,
            start_published_date=RECENT_WINDOW_START,
            query_from=query_from,
        )
    )
    calls.append(
        SearchCall(
            id="q3",
            role="origin_window",
            query=search_query,
            search_type="auto",
            num_results=10,
            end_published_date=origin_end,
            origin_strategy=origin_strategy,
            query_from=query_from,
        )
    )

    if include_synthesis:
        calls.append(
            SearchCall(
                id="q4",
                role="synthesis",
                query=search_query,
                search_type="auto",
                num_results=10,
                with_synthesis=True,
                query_from=query_from,
            )
        )

    if snapshot_as_of:
        calls.append(
            SearchCall(
                id="qs",
                role="snapshot_search",
                query=search_query,
                search_type="auto",
                num_results=10,
                snapshot_as_of=snapshot_as_of,
                query_from=query_from,
            )
        )
        warnings.append(
            "Snapshot is a Data-engineer call. Log it in the Snapshot ledger. "
            "The current key returns 403 SNAPSHOT_NOT_ON_PLAN until the account is topped up."
        )

    return QueryPlan(
        claim_text=claim_text,
        raw=raw,
        input_kind=input_kind,
        roles=[call.role for call in calls],
        calls=calls,
        highlights_query=claim_text if query_from == "claim_text" else "",
        snapshot_as_of=snapshot_as_of,
        cache_mode=mode,
        warnings=warnings,
    )
