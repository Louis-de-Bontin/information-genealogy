"""Query plan, Exa client, contract export, InvestigationPlayback.

This is the seam the backend calls for a live investigation:

1. Plan the claim (`plan.query_plan`).
2. For an article URL, read the page through Exa contents and pull the claim
   out of it (Grok when a key is set, else the page title).
3. Run the search calls. The origin window is bounded by the earliest page
   the main search found, so it looks for older versions of the claim.
4. Map results onto the Exa contract and build playback with the judge.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any, Callable

from ai_layer.engine import BuildResult, build_graph_result
from ai_layer.exa_adapt import to_exa_export
from ai_layer.exa_client import ExaClient
from ai_layer.grok_client import GrokUnavailable, complete_json, extract_model
from ai_layer.models import SearchCall
from ai_layer.plan import _is_demo_claim, query_plan

log = logging.getLogger("ai_layer")

_SKIPPED_ROLES = {"synthesis", "snapshot_search"}
_ORIGIN_SPAN = timedelta(days=365)


class InvestigationInputError(ValueError):
    """The input cannot be researched (for example an x.com post Exa cannot read)."""


@dataclass
class ExaRun:
    mode: str
    export: dict[str, Any]
    result: BuildResult


def _parse(value: Any) -> datetime | None:
    if not value or not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)


def _origin_end(main_response: dict[str, Any]) -> str | None:
    """One year after the earliest dated result of the main search."""
    dates = [_parse(item.get("publishedDate")) for item in main_response.get("results") or []]
    dated = [item for item in dates if item is not None]
    if not dated:
        return None
    end = min(dated) + _ORIGIN_SPAN
    return end.strftime("%Y-%m-%dT%H:%M:%S.000Z")


def _claim_from_page(page: dict[str, Any], url: str) -> str:
    """The main factual claim of an article. Grok when available, else the title."""
    title = str(page.get("title") or "").strip()
    text = str(page.get("text") or " ".join(page.get("highlights") or [])).strip()
    if text:
        try:
            raw = complete_json(
                model=extract_model(),
                system=(
                    "Read the article and state its single most shareable factual claim "
                    "as one plain sentence under 30 words. Use only the article."
                ),
                user=f"URL: {url}\nTitle: {title}\n\n{text[:4000]}",
                schema_name="article_claim",
                schema={
                    "type": "object",
                    "additionalProperties": False,
                    "required": ["claim"],
                    "properties": {"claim": {"type": "string"}},
                },
                max_completion_tokens=300,
            )
            claim = str(raw.get("claim") or "").strip()
            if claim:
                return claim
        except GrokUnavailable as exc:
            log.warning("Claim extraction fell back to the page title: %s", exc)
    if title:
        return title
    raise InvestigationInputError("Exa could not read that page. Paste the claim text instead.")


def investigate_with_exa(
    claim: str,
    *,
    mode: str | None = None,
    judge: str | None = None,
    client: ExaClient | None = None,
    on_after_exa: Callable[[dict[str, Any]], None] | None = None,
) -> ExaRun:
    """Plan the claim, fetch Exa results, and build playback.

    `mode` defaults through `resolve_mode`: mock when no `EXA_API_KEY` is set.
    """
    plan = query_plan(claim, cache_mode="offline")
    exa = client or ExaClient(mode=mode)
    warnings = list(plan.warnings)

    if not plan.calls:
        if plan.input_kind == "social_post_url":
            raise InvestigationInputError(
                "Exa cannot read x.com posts. Paste the claim from the post as text instead."
            )
        raise InvestigationInputError("Nothing to search for this input.")

    seed = next((call for call in plan.calls if call.role == "seed"), None)
    if seed is not None:
        url = plan.raw
        contents = exa.get_contents([url])
        page = next(iter(contents.get("results") or []), None)
        if page is None:
            raise InvestigationInputError("Exa could not read that page. Paste the claim text instead.")
        claim_text = _claim_from_page(page, url)
        replanned = query_plan(claim_text, cache_mode="offline")
        plan = replanned.model_copy(update={"raw": url, "input_kind": plan.input_kind})
        warnings = [w for w in warnings if "seed" not in w.lower()]
        warnings.append(f"Claim read from the page: {claim_text}")

    if exa.mode == "mock" and plan.claim_text and not _is_demo_claim(plan.claim_text):
        warnings.append(
            "Mock Exa only has the D1 fixture for "
            '"85% of Facebook videos are watched without sound". '
            "These results are that corpus, not a live search for this claim."
        )

    batches: list[tuple[SearchCall, dict[str, Any]]] = []
    main_response: dict[str, Any] | None = None
    for call in plan.calls:
        if call.role in _SKIPPED_ROLES:
            warnings.append(
                f"Skipped {call.id} ({call.role}). This client runs /search with highlights only."
            )
            continue
        if call.role == "origin_window" and call.end_published_date is None:
            end = _origin_end(main_response or {})
            if end is None:
                warnings.append("Skipped the origin window: the main search returned no dated pages.")
                continue
            call = call.model_copy(update={"end_published_date": end, "origin_strategy": None})
        query = call.query or plan.claim_text
        response = exa.search(
            query,
            search_type=call.search_type,
            num_results=call.num_results,
            start_published_date=call.start_published_date,
            end_published_date=call.end_published_date,
        )
        if call.role == "main":
            main_response = response
        batches.append((call, response))
    export = to_exa_export(plan, batches, mock=exa.mode == "mock", warnings=warnings)
    if on_after_exa is not None:
        on_after_exa(export)
    from ai_layer.judge_config import resolve_judge

    result = build_graph_result(export, judge=resolve_judge(judge))
    return ExaRun(mode=exa.mode, export=export, result=result)
