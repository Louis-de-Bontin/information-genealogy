"""Query plan, Exa client, contract export, InvestigationPlayback.

This is the demo seam. Data still owns live Exa spend in `pipeline/exa`.
Here the same query plan is run through `ExaClient` so a missing key still
produces playback from the committed fixture.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from ai_layer.engine import BuildResult, build_graph_result
from ai_layer.exa_adapt import to_exa_export
from ai_layer.exa_client import ExaClient
from ai_layer.models import SearchCall
from ai_layer.plan import _is_demo_claim, query_plan

_SKIPPED_ROLES = {"synthesis", "snapshot_search"}


@dataclass
class ExaRun:
    mode: str
    export: dict[str, Any]
    result: BuildResult


def investigate_with_exa(
    claim: str,
    *,
    mode: str | None = None,
    judge: str = "offline",
    client: ExaClient | None = None,
) -> ExaRun:
    """Plan the claim, fetch Exa results, and build playback.

    `mode` defaults through `resolve_mode`: mock when no `EXA_API_KEY` is set.
    The offline judge is the default so this path needs no xAI key either.
    """
    plan = query_plan(claim, cache_mode="offline")
    exa = client or ExaClient(mode=mode)
    warnings = list(plan.warnings)
    if exa.mode == "mock" and plan.claim_text and not _is_demo_claim(plan.claim_text):
        warnings.append(
            "Mock Exa only has the D1 fixture for "
            '"85% of Facebook videos are watched without sound". '
            "These results are that corpus, not a live search for this claim."
        )
    batches: list[tuple[SearchCall, dict[str, Any]]] = []
    for call in plan.calls:
        if call.role in _SKIPPED_ROLES:
            warnings.append(
                f"Skipped {call.id} ({call.role}). This client runs /search with highlights only."
            )
            continue
        query = call.query or plan.claim_text
        response = exa.search(
            query,
            search_type=call.search_type,
            num_results=call.num_results,
            start_published_date=call.start_published_date,
            end_published_date=call.end_published_date,
        )
        batches.append((call, response))
    export = to_exa_export(plan, batches, mock=exa.mode == "mock", warnings=warnings)
    result = build_graph_result(export, judge=judge)
    return ExaRun(mode=exa.mode, export=export, result=result)
