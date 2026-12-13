"""Extend an existing investigation graph with a claim variant (incremental merge)."""

from __future__ import annotations

import copy
import hashlib
import logging
import os
import re
import time
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeout
from datetime import datetime, timezone
from typing import Any

from ai_layer.canonical_claim import canonicalize_claim
from ai_layer.engine import Judgment, judge_offline, judge_variant_additions_grok
from ai_layer.exa_adapt import to_exa_export
from ai_layer.exa_client import ExaClient
from ai_layer.grok_client import GrokUnavailable, complete_json, extract_model
from ai_layer.models import QueryPlan, SearchCall
from ai_layer.playback import sync_milestone_times, to_playback
from ai_layer.url_normalize import normalize_url

log = logging.getLogger("ai_layer.variant")

_VARIANT_PARENT_TIMEOUT_S = 4.0
_VARIANT_JUDGE_TIMEOUT_S = 14.0
_VARIANT_GROK_RETRY_S = 8.0


def _variant_node_id(investigation_id: str, raw_input: str) -> str:
    digest = hashlib.sha1(f"{investigation_id}|{raw_input}".encode()).hexdigest()[:10]
    return f"vin_{digest}"


def _figure_tokens(text: str) -> set[str]:
    return set(re.findall(r"\d+(?:\.\d+)?", text))


def _max_variant_new_nodes() -> int:
    raw = os.environ.get("AI_MAX_VARIANT_NEW_NODES", "8").strip()
    try:
        return max(1, min(20, int(raw)))
    except ValueError:
        return 8


def _max_variant_exa_calls() -> int:
    raw = os.environ.get("VARIANT_EXA_MAX_CALLS", "2").strip()
    try:
        return max(1, min(3, int(raw)))
    except ValueError:
        return 2


def _mutation_summary(ancestor: str, new: str) -> str | None:
    a, b = _figure_tokens(ancestor), _figure_tokens(new)
    if a and b and a != b:
        return f"{sorted(a)[0]}% -> {sorted(b)[0]}%"
    if canonicalize_claim(ancestor) != canonicalize_claim(new):
        return "Wording or scope changed."
    return None


def apply_variant_conclusion(
    playback: dict[str, Any],
    *,
    focal_claim: str,
    variant_claim: str,
) -> None:
    mutation = _mutation_summary(focal_claim, variant_claim)
    conclusion = playback.setdefault(
        "conclusion",
        {"assessment": "mixed", "summary": "", "unresolved": []},
    )
    prior = str(conclusion.get("summary") or "").strip()
    if mutation and "%" in mutation:
        note = (
            f"The traced focal claim is «{focal_claim}». "
            f"A later variant («{variant_claim}», {mutation}) was added to this graph "
            f"and appears as a mutation of the original wording."
        )
    else:
        note = (
            f"The traced focal claim is «{focal_claim}». "
            f"A later variant («{variant_claim}») extends this lineage."
        )
    if prior and variant_claim.lower() not in prior.lower():
        conclusion["summary"] = f"{prior} {note}".strip()[:900]
    elif not prior:
        conclusion["summary"] = note[:900]
    if mutation:
        conclusion["assessment"] = "mixed"


def _grok_json_with_retry(**kwargs: Any) -> dict[str, Any]:
    timeout = float(kwargs.pop("timeout_s", _VARIANT_PARENT_TIMEOUT_S))
    retry = float(kwargs.pop("retry_timeout_s", _VARIANT_GROK_RETRY_S))
    try:
        return complete_json(**kwargs, timeout_s=timeout)
    except GrokUnavailable:
        return complete_json(**kwargs, timeout_s=retry)


def _pick_parent_with_grok(nodes: list[dict[str, Any]], new_claim: str, fallback: str | None) -> str | None:
    packets = [
        {"id": n["id"], "at": n.get("at"), "excerpt": str(n.get("excerpt") or "")[:160]}
        for n in nodes[:12]
    ]
    schema: dict[str, Any] = {
        "type": "object",
        "additionalProperties": False,
        "required": ["parent_id"],
        "properties": {"parent_id": {"type": ["string", "null"]}},
    }
    try:
        raw = _grok_json_with_retry(
            model=extract_model(),
            system="Pick the single existing node id that is the closest earlier source for this claim variant.",
            user=__import__("json").dumps({"claim": new_claim, "nodes": packets}, ensure_ascii=False),
            schema_name="variant_parent",
            schema=schema,
            max_completion_tokens=120,
            timeout_s=_VARIANT_PARENT_TIMEOUT_S,
        )
        parent = raw.get("parent_id")
        if parent and any(n["id"] == parent for n in nodes):
            return str(parent)
    except GrokUnavailable:
        log.warning("variant parent picker fell back to origin")
    return fallback


def _cap_mention_passages(mentions: list[dict[str, Any]], *, limit: int = 220) -> list[dict[str, Any]]:
    capped: list[dict[str, Any]] = []
    for mention in mentions:
        item = dict(mention)
        for key in ("highlights", "snippet"):
            if key in item and isinstance(item[key], list):
                item[key] = [str(x)[:limit] for x in item[key]]
            elif key in item:
                item[key] = str(item[key])[:limit]
        capped.append(item)
    return capped


def _judge_new_mentions(
    new_mentions: list[dict[str, Any]],
    *,
    new_claim: str,
    parent_id: str | None,
    variant_id: str,
    judge: str,
) -> list[Judgment]:
    mini_exa: dict[str, Any] = {
        "input": {"claim_text": new_claim},
        "origin_candidate": {"mention_id": parent_id} if parent_id else None,
        "variant_mode": True,
    }
    offline = judge_offline(new_mentions, mini_exa)
    for item in offline:
        item.is_origin = False
        if item.id == variant_id and parent_id:
            item.parent_id = parent_id
            item.edge_type = "mutated-to"
            item.stance = "repeats_as_fact"
            item.cluster_id = "c_mutated_variant"
            item.evidence = "Variant wording differs from the traced claim."
        elif parent_id and (item.parent_id is None or item.parent_id == item.id):
            item.parent_id = parent_id
            if item.edge_type in {None, "none"}:
                item.edge_type = "derived-from"

    if judge != "grok":
        return offline

    capped = _cap_mention_passages(new_mentions, limit=400)
    pool = ThreadPoolExecutor(max_workers=1)
    try:
        future = pool.submit(
            judge_variant_additions_grok,
            capped,
            claim=new_claim,
            parent_id=parent_id,
            offline=offline,
            timeout_s=_VARIANT_JUDGE_TIMEOUT_S,
        )
        try:
            judged = future.result(timeout=_VARIANT_JUDGE_TIMEOUT_S + 1.0)
            for item in judged:
                item.is_origin = False
                if item.id == variant_id and parent_id:
                    item.parent_id = parent_id
                    item.edge_type = "mutated-to"
            return judged
        except FuturesTimeout:
            log.warning("variant Grok judge timed out after %.1fs; using offline labels", _VARIANT_JUDGE_TIMEOUT_S)
            return offline
    except GrokUnavailable as exc:
        log.warning("variant Grok judge unavailable: %s", exc)
        return offline
    except Exception as exc:  # noqa: BLE001
        log.warning("variant Grok judge failed (%s); using offline labels", exc)
        return offline
    finally:
        pool.shutdown(wait=False, cancel_futures=True)


def _append_playback_slice(
    playback: dict[str, Any],
    *,
    partial: dict[str, Any],
    existing_ids: set[str],
) -> None:
    for node in partial.get("nodes") or []:
        if node["id"] not in existing_ids:
            playback.setdefault("nodes", []).append(node)
            existing_ids.add(node["id"])
    edge_ids = {e["id"] for e in playback.get("edges") or []}
    for edge in partial.get("edges") or []:
        if edge["id"] not in edge_ids:
            playback.setdefault("edges", []).append(edge)
            edge_ids.add(edge["id"])
    ms_ids = {m["id"] for m in playback.get("milestones") or []}
    for milestone in partial.get("milestones") or []:
        if milestone["id"] not in ms_ids:
            playback.setdefault("milestones", []).append(milestone)
            ms_ids.add(milestone["id"])


def merge_variant_playback(
    existing: dict[str, Any],
    *,
    investigation_id: str,
    raw_input: str,
    new_claim: str,
    ancestor_claim: str,
    exa_export: dict[str, Any] | None,
    judge: str,
) -> dict[str, Any]:
    t0 = time.monotonic()
    phase: dict[str, float] = {}

    inv_existing = existing.get("investigation") or {}
    focal_claim = str(inv_existing.get("claim") or ancestor_claim)
    focal_question = str(inv_existing.get("question") or focal_claim)
    playback = copy.deepcopy(existing)
    existing_ids = {str(n["id"]) for n in playback.get("nodes") or []}
    prior_count = len(existing_ids)

    nodes = list(existing.get("nodes") or [])
    origin = next((n for n in nodes if n.get("role") == "primary_evidence"), nodes[0] if nodes else None)

    t_parent = time.monotonic()
    parent_id = _pick_parent_with_grok(nodes, new_claim, origin["id"] if origin else None)
    phase["parent_s"] = time.monotonic() - t_parent

    variant_id = _variant_node_id(investigation_id, raw_input)
    url = raw_input if raw_input.startswith("http") else f"input://variant/{variant_id}"
    stub = {
        "id": variant_id,
        "url": normalize_url(url) if url.startswith("http") else url,
        "domain": "user-input",
        "platform": "web",
        "title": "Claim variant",
        "published_date": datetime.now(timezone.utc).isoformat(),
        "date_quality": "ok",
        "highlights": [new_claim[:400]],
        "snippet": new_claim[:400],
        "found_by": ["variant"],
        "rank": {"variant": 1},
        "figures": [float(x) for x in _figure_tokens(new_claim) if x],
        "claim_figure_match": True,
        "names_origin_domain": False,
    }

    new_mentions: list[dict[str, Any]] = [stub]
    if exa_export:
        fresh = [
            m
            for m in exa_export.get("mentions") or []
            if str(m.get("id")) not in existing_ids
        ]
        new_mentions.extend(fresh[: _max_variant_new_nodes() - 1])

    t_judge = time.monotonic()
    judgments = _judge_new_mentions(
        new_mentions,
        new_claim=new_claim,
        parent_id=parent_id,
        variant_id=variant_id,
        judge=judge,
    )
    phase["judge_s"] = time.monotonic() - t_judge

    mini_exa = {
        "input": {"claim_text": new_claim},
        "origin_candidate": {"mention_id": parent_id} if parent_id else None,
        "focal_claim": focal_claim,
        "variant_claim": new_claim,
        "variant_mode": True,
    }
    partial = to_playback(mini_exa, new_mentions, judgments)
    _append_playback_slice(playback, partial=partial, existing_ids=existing_ids)
    sync_milestone_times(playback)

    mutation = _mutation_summary(ancestor_claim, new_claim)
    if parent_id:
        edge_id = f"e-{variant_id}-variant"
        playback["edges"] = [e for e in playback.get("edges") or [] if e.get("id") != edge_id]
        playback.setdefault("edges", []).append(
            {
                "id": edge_id,
                "fromId": variant_id,
                "toId": parent_id,
                "kind": "possible_derivation",
                "evidence": {
                    "url": stub["url"],
                    "quote": new_claim[:400],
                    "reason": mutation or "Variant of the traced claim.",
                    "mutationSummary": mutation,
                },
            }
        )

    inv = playback.setdefault("investigation", {})
    inv["id"] = investigation_id
    inv["question"] = focal_question
    inv["claim"] = focal_claim
    inv["status"] = "ready"
    reaction = playback.get("reaction") or {}
    if reaction.get("status") not in {"available", "unavailable"}:
        playback["reaction"] = {"status": "unavailable", "buckets": []}

    t_conclusion = time.monotonic()
    apply_variant_conclusion(playback, focal_claim=focal_claim, variant_claim=new_claim)
    phase["conclusion_s"] = time.monotonic() - t_conclusion
    phase["merge_s"] = time.monotonic() - t0 - sum(phase.values())

    new_count = len(playback.get("nodes") or [])
    log.info(
        "variant_extend investigation=%s nodes %s→%s phases parent=%.2fs judge=%.2fs conclusion=%.2fs total=%.2fs",
        investigation_id,
        prior_count,
        new_count,
        phase.get("parent_s", 0),
        phase.get("judge_s", 0),
        phase.get("conclusion_s", 0),
        time.monotonic() - t0,
    )
    return playback


def run_variant_exa_search(claim: str, *, client: ExaClient | None = None) -> dict[str, Any]:
    t0 = time.monotonic()
    exa = client or ExaClient()
    max_calls = _max_variant_exa_calls()
    queries = [claim]
    batches: list[tuple[SearchCall, dict[str, Any]]] = []
    warnings = ["Variant extension search"]
    for idx, query in enumerate(queries):
        if idx >= max_calls:
            break
        call = SearchCall(
            id=f"variant-{idx}",
            role="main",
            query=query,
            search_type="auto",
            num_results=5,
        )
        batches.append((call, exa.search(query, num_results=5)))
    plan = QueryPlan(
        claim_text=claim,
        raw=claim,
        input_kind="claim_text",
        roles=["main"],
        calls=[],
    )
    export = to_exa_export(plan, batches, mock=exa.mode == "mock", warnings=warnings)
    cap = _max_variant_new_nodes()
    mentions = export.get("mentions") or []
    if len(mentions) > cap:
        export["mentions"] = mentions[:cap]
    log.info(
        "variant_extend exa calls=%s mentions=%s elapsed=%.2fs",
        len(batches),
        len(export.get("mentions") or []),
        time.monotonic() - t0,
    )
    return export