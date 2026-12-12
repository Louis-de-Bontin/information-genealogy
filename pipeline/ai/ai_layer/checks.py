"""Semantic checks for InvestigationPlayback. The TypeScript contract is the source of truth."""

from __future__ import annotations

from typing import Any

_ROLES = {
    "primary_evidence",
    "reports",
    "repeats",
    "clarifies",
    "corrects",
    "retracts",
}
_KINDS = {"cites", "quotes", "possible_derivation", "corrects", "retracts"}
_MILESTONES = {
    "earliest_observed",
    "wording_changed",
    "spread",
    "official_response",
    "correction",
}
_ASSESSMENTS = {"supported", "contradicted", "mixed", "unresolved"}
_STATUSES = {"queued", "researching", "ready", "failed"}
_REACTIONS = {"pending", "available", "unavailable"}


def validate_playback(playback: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    investigation = playback.get("investigation")
    if not isinstance(investigation, dict):
        return ["investigation must be an object"]
    if investigation.get("status") not in _STATUSES:
        errors.append(f"investigation.status {investigation.get('status')!r} is not in the handoff")
    if "isExample" in investigation:
        errors.append("investigation.isExample is not in the handoff contract")

    nodes = playback.get("nodes")
    edges = playback.get("edges")
    milestones = playback.get("milestones")
    if not isinstance(nodes, list) or not isinstance(edges, list) or not isinstance(milestones, list):
        return errors + ["nodes, edges, and milestones must be arrays"]

    ids = {node.get("id") for node in nodes}
    nodes_by_id = {node.get("id"): node for node in nodes}
    origins = [node for node in nodes if node.get("role") == "primary_evidence"]
    if nodes and not origins:
        errors.append("expected at least one primary_evidence node")

    for node in nodes:
        if node.get("role") not in _ROLES:
            errors.append(f"{node.get('id')}: bad role {node.get('role')!r}")
        at = node.get("at")
        if at is not None and not isinstance(at, int):
            errors.append(f"{node.get('id')}: at must be unix ms or null")
        if not isinstance(node.get("url"), str) or not isinstance(node.get("excerpt"), str):
            errors.append(f"{node.get('id')}: url and excerpt must be strings")

    for edge in edges:
        if edge.get("fromId") not in ids or edge.get("toId") not in ids:
            errors.append(f"{edge.get('id')}: edge endpoint is missing")
        if edge.get("kind") not in _KINDS:
            errors.append(f"{edge.get('id')}: bad kind {edge.get('kind')!r}")
        evidence = edge.get("evidence") or {}
        if not isinstance(evidence.get("quote"), str):
            errors.append(f"{edge.get('id')}: evidence.quote must be a string")

    edge_ids = {edge.get("id") for edge in edges}
    for milestone in milestones:
        if milestone.get("kind") not in _MILESTONES:
            errors.append(f"{milestone.get('id')}: bad milestone kind")
        if not isinstance(milestone.get("title"), str) or not isinstance(milestone.get("detail"), str):
            errors.append(f"{milestone.get('id')}: milestone needs title and detail")
        if not isinstance(milestone.get("at"), int):
            errors.append(f"{milestone.get('id')}: milestone at must be unix ms")
        for node_id in milestone.get("nodeIds") or []:
            if node_id not in ids:
                errors.append(f"{milestone.get('id')}: unknown node {node_id}")
        if not isinstance(milestone.get("edgeIds"), list):
            errors.append(f"{milestone.get('id')}: milestone needs edgeIds")
        for edge_id in milestone.get("edgeIds") or []:
            if edge_id not in edge_ids:
                errors.append(f"{milestone.get('id')}: unknown edge {edge_id}")
        node_times = [
            nodes_by_id[nid]["at"]
            for nid in milestone.get("nodeIds") or []
            if nid in nodes_by_id and isinstance(nodes_by_id[nid].get("at"), int)
        ]
        if node_times and isinstance(milestone.get("at"), int):
            kind = milestone.get("kind")
            expected = min(node_times) if kind == "earliest_observed" else max(node_times)
            if milestone["at"] != expected:
                errors.append(
                    f"{milestone.get('id')}: milestone at should be {expected}, got {milestone['at']}"
                )

    reaction = playback.get("reaction") or {}
    if reaction.get("status") not in _REACTIONS:
        errors.append("reaction.status is missing")
    if reaction.get("status") != "available" and reaction.get("buckets"):
        errors.append("unavailable reactions must not include buckets")

    conclusion = playback.get("conclusion")
    if conclusion is not None:
        if conclusion.get("assessment") not in _ASSESSMENTS:
            errors.append("conclusion.assessment is not a known value")
        for node_id in conclusion.get("evidenceNodeIds") or []:
            if node_id not in ids:
                errors.append(f"conclusion cites unknown node {node_id}")
    return errors


def validate_graph(playback: dict[str, Any]) -> list[str]:
    """Name kept so the CLI and tests call one function."""
    return validate_playback(playback)
