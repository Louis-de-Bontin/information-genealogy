"""Extend an existing investigation graph with a claim variant."""

from __future__ import annotations

import hashlib
import logging
import re
from datetime import datetime, timezone
from typing import Any

from ai_layer.canonical_claim import canonicalize_claim
from ai_layer.engine import build_graph_result
from ai_layer.exa_adapt import to_exa_export
from ai_layer.exa_client import ExaClient
from ai_layer.grok_client import GrokUnavailable, complete_json, extract_model
from ai_layer.models import QueryPlan, SearchCall
from ai_layer.url_normalize import normalize_url

log = logging.getLogger("ai_layer.variant")

_VARIANT_PARENT_TIMEOUT_S = 6.0


def _variant_node_id(investigation_id: str, raw_input: str) -> str:
    digest = hashlib.sha1(f"{investigation_id}|{raw_input}".encode()).hexdigest()[:10]
    return f"vin_{digest}"


def _figure_tokens(text: str) -> set[str]:
    return set(re.findall(r"\d+(?:\.\d+)?", text))


def _nodes_to_mentions(nodes: list[dict[str, Any]]) -> list[dict[str, Any]]:
    mentions: list[dict[str, Any]] = []
    for node in nodes:
        mid = str(node["id"])
        url = str(node.get("url") or "")
        published = None
        if isinstance(node.get("at"), int):
            published = datetime.fromtimestamp(node["at"] / 1000, tz=timezone.utc).isoformat()
        mentions.append(
            {
                "id": mid,
                "url": url,
                "domain": str(node.get("publisher") or "unknown"),
                "platform": "web",
                "title": str(node.get("title") or ""),
                "published_date": published,
                "date_quality": "ok" if published else "missing",
                "highlights": [str(node.get("excerpt") or "")],
                "snippet": str(node.get("excerpt") or ""),
                "found_by": ["existing"],
                "rank": {"existing": 1},
                "figures": [float(x) for x in _figure_tokens(str(node.get("excerpt") or "")) if x],
                "claim_figure_match": True,
                "names_origin_domain": False,
            }
        )
    return mentions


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


def _pick_parent_with_grok(nodes: list[dict[str, Any]], new_claim: str, fallback: str | None) -> str | None:
    packets = [{"id": n["id"], "at": n.get("at"), "excerpt": str(n.get("excerpt") or "")[:400]} for n in nodes[:30]]
    schema: dict[str, Any] = {
        "type": "object",
        "additionalProperties": False,
        "required": ["parent_id"],
        "properties": {"parent_id": {"type": ["string", "null"]}},
    }
    try:
        raw = complete_json(
            model=extract_model(),
            system="Pick the single existing node id that is the closest earlier source for this claim variant.",
            user=__import__("json").dumps({"claim": new_claim, "nodes": packets}, ensure_ascii=False),
            schema_name="variant_parent",
            schema=schema,
            max_completion_tokens=200,
            timeout_s=_VARIANT_PARENT_TIMEOUT_S,
        )
        parent = raw.get("parent_id")
        if parent and any(n["id"] == parent for n in nodes):
            return str(parent)
    except GrokUnavailable:
        log.warning("variant parent picker fell back to origin")
    return fallback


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
    inv_existing = existing.get("investigation") or {}
    focal_claim = str(inv_existing.get("claim") or ancestor_claim)
    focal_question = str(inv_existing.get("question") or focal_claim)
    prior_count = len(existing.get("nodes") or [])

    nodes = list(existing.get("nodes") or [])
    origin = next((n for n in nodes if n.get("role") == "primary_evidence"), nodes[0] if nodes else None)
    parent_id = _pick_parent_with_grok(nodes, new_claim, origin["id"] if origin else None)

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
        "highlights": [new_claim],
        "snippet": new_claim,
        "found_by": ["variant"],
        "rank": {"variant": 1},
        "figures": [float(x) for x in _figure_tokens(new_claim) if x],
        "claim_figure_match": True,
        "names_origin_domain": False,
    }

    mentions = _nodes_to_mentions(nodes)
    by_mid = {m["id"]: m for m in mentions}
    by_mid[variant_id] = stub
    if exa_export:
        for mention in exa_export.get("mentions") or []:
            by_mid[str(mention["id"])] = mention

    origin_candidate = None
    if origin:
        origin_candidate = {"mention_id": origin["id"], "basis": "existing graph", "confidence": "stored"}

    exa_output: dict[str, Any] = {
        "input": {"claim_text": new_claim, "raw": raw_input},
        "mentions": list(by_mid.values()),
        "origin_candidate": origin_candidate,
        "variant_mode": True,
        "ancestor_claim": ancestor_claim,
        "focal_claim": focal_claim,
        "variant_claim": new_claim,
    }
    result = build_graph_result(exa_output, judge=judge)
    playback = result.graph
    mutation = _mutation_summary(ancestor_claim, new_claim)
    if parent_id:
        edge_id = f"e-{variant_id}-variant"
        playback["edges"] = [e for e in playback.get("edges") or [] if e.get("id") != edge_id]
        playback["edges"].append(
            {
                "id": edge_id,
                "fromId": variant_id,
                "toId": parent_id,
                "kind": "possible_derivation",
                "evidence": {
                    "url": stub["url"],
                    "quote": new_claim,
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

    new_count = len(playback.get("nodes") or [])
    if prior_count and new_count < prior_count:
        log.warning(
            "variant merge shrank node count %s -> %s; keeping prior nodes",
            prior_count,
            new_count,
        )
        prior_ids = {n["id"] for n in nodes}
        merged_nodes = list(existing.get("nodes") or [])
        for node in playback.get("nodes") or []:
            if node["id"] not in prior_ids:
                merged_nodes.append(node)
        playback["nodes"] = merged_nodes

    return playback


def run_variant_exa_search(claim: str, *, client: ExaClient | None = None) -> dict[str, Any]:
    exa = client or ExaClient()
    response = exa.search(claim, num_results=5)
    plan = QueryPlan(
        claim_text=claim,
        raw=claim,
        input_kind="claim_text",
        roles=["main"],
        calls=[],
    )
    batch = (SearchCall(id="variant", role="main", query=claim, search_type="auto", num_results=5), response)
    return to_exa_export(plan, [batch], mock=exa.mode == "mock", warnings=["Variant extension search"])