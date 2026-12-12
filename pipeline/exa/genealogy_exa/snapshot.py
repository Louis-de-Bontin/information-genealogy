"""Exa Snapshot - GUARDED. Not available on the free Starter plan (API returns 403 SNAPSHOT_NOT_ON_PLAN).

Facts from https://exa.ai/docs/search/snapshot.md (checked 2026-12-12):
  * Search: contents={"snapshot_as_of": ISO8601, ...} ; Contents: snapshot_as_of=... at top level.
  * Developer plan: 100 requests total, <=10 search results or 1 contents URL per request, 5-month rolling window.
  * Do NOT combine with livecrawl, livecrawl_timeout, max_age_hours or subpages (INVALID_REQUEST).
  * Search types supported: auto, fast, instant, lite (deep-lite only where enabled; not deep/deep-reasoning).
  * Snapshot-specific pricing is NOT documented in the pages checked; the ledger estimate uses the standard
    /search and /contents rates and is only an estimate.

To run a call BOTH must hold: GenealogyExa(...) is passed enabled=True here AND env GENEALOGY_ALLOW_SNAPSHOT=1.
Every attempt (success or error) is appended to snapshot-ledger.md.
"""
from __future__ import annotations

import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

from .client import FetchResult, GenealogyExa, iso_utc, DateLike

SNAPSHOT_SEARCH_TYPES = {"auto", "fast", "instant", "lite"}
DEFAULT_LEDGER = Path(__file__).resolve().parent.parent / "snapshot-ledger.md"
LEDGER_HEADER = (
    "# Snapshot ledger\n\n"
    "Every Exa Snapshot call attempt is logged here. Snapshot is NOT available on the free Starter plan.\n"
    "Est cost uses standard (non-Snapshot) rates and is an estimate only.\n\n"
    "| timestamp (UTC) | query | cutoff date | results | est cost | purpose |\n"
    "|---|---|---|---|---|---|\n"
)


class SnapshotDisabled(RuntimeError):
    pass


def _guard(enabled: bool) -> None:
    if not enabled or os.environ.get("GENEALOGY_ALLOW_SNAPSHOT") != "1":
        raise SnapshotDisabled(
            "Snapshot is disabled. Requires enabled=True and env GENEALOGY_ALLOW_SNAPSHOT=1, "
            "and a plan that includes Snapshot (not the free Starter plan)."
        )


def log_ledger(query: str, cutoff: str, results: str, est_cost: str, purpose: str, ledger: Path = DEFAULT_LEDGER) -> None:
    ledger = Path(ledger)
    if not ledger.exists():
        ledger.write_text(LEDGER_HEADER, encoding="utf-8")
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    cell = lambda s: str(s).replace("|", "\\|").replace("\n", " ")
    with ledger.open("a", encoding="utf-8") as f:
        f.write("| %s |\n" % " | ".join(cell(x) for x in (ts, query, cutoff, results, est_cost, purpose)))


def _search_estimate(n: int) -> float:
    # standard /search auto/fast: $7/1k requests incl. 10 results (pricing page). Estimate only.
    return 7 / 1000 + max(0, n - 10) / 1000


def snapshot_search(
    client: GenealogyExa,
    query: str,
    as_of: DateLike,
    *,
    purpose: str,
    enabled: bool = False,
    num_results: int = 5,
    type: str = "auto",
    highlights: bool = True,
    text_max_characters: Optional[int] = 10000,
    ledger: Path = DEFAULT_LEDGER,
) -> FetchResult:
    _guard(enabled)
    if type not in SNAPSHOT_SEARCH_TYPES:
        raise ValueError("Snapshot search supports types %s" % sorted(SNAPSHOT_SEARCH_TYPES))
    if num_results > 10:
        raise ValueError("Developer-plan Snapshot allows <=10 results per request")
    cutoff = iso_utc(as_of)
    contents: Dict[str, Any] = {"snapshot_as_of": cutoff}
    if highlights:
        contents["highlights"] = True
    if text_max_characters:
        contents["text"] = {"max_characters": text_max_characters}
    params = {"query": query, "num_results": num_results, "type": type, "contents": contents}
    est = "$%.4f" % _search_estimate(num_results)
    try:
        fr = client._execute("search", params, query, refresh=False)
    except Exception as e:
        log_ledger(query, cutoff, "ERROR: %s" % type_name(e), est, purpose, ledger)
        raise
    log_ledger(query, cutoff, str(len(fr.records)) + (" (cache)" if fr.cache_hit else ""), est if not fr.cache_hit else "$0", purpose, ledger)
    return fr


def snapshot_contents(
    client: GenealogyExa,
    url: str,
    as_of: DateLike,
    *,
    purpose: str,
    enabled: bool = False,
    text_max_characters: Optional[int] = 10000,
    ledger: Path = DEFAULT_LEDGER,
) -> FetchResult:
    _guard(enabled)
    cutoff = iso_utc(as_of)
    params: Dict[str, Any] = {"urls": [url], "snapshot_as_of": cutoff,
                              "text": {"max_characters": text_max_characters} if text_max_characters else True}
    try:
        fr = client._execute("contents", params, None, refresh=False)
    except Exception as e:
        log_ledger(url, cutoff, "ERROR: %s" % type_name(e), "$0.0010", purpose, ledger)
        raise
    log_ledger(url, cutoff, str(len(fr.records)) + (" (cache)" if fr.cache_hit else ""), "$0.0010" if not fr.cache_hit else "$0", purpose, ledger)
    return fr


def type_name(e: BaseException) -> str:
    return type(e).__name__
