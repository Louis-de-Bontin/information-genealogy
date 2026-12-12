"""Mirror contracts/fixtures/demo-claim-frames.py buildPublishBatchFrames for the worker."""

from __future__ import annotations

import copy
from typing import Any

EMPTY_REACTION: dict[str, Any] = {"status": "unavailable", "buckets": []}


def sort_by_at(nodes: list[dict[str, Any]]) -> list[dict[str, Any]]:
    def key(n: dict[str, Any]) -> tuple[int, int, str]:
        at = n.get("at")
        if at is None:
            return (1, 0, n.get("id", ""))
        return (0, int(at), n.get("id", ""))

    return sorted(nodes, key=key)


def build_publish_batch_frames(playback: dict[str, Any]) -> list[dict[str, Any]]:
    inv = playback["investigation"]
    researching = {**inv, "status": "researching"}
    nodes = playback.get("nodes") or []
    edges = playback.get("edges") or []
    milestones = playback.get("milestones") or []
    reaction = playback.get("reaction") or {"status": "pending", "buckets": []}
    conclusion = playback.get("conclusion")

    question = inv.get("question") or ""
    input_node = next((n for n in nodes if n.get("url") == question), None)
    if input_node is None:
        input_node = next((n for n in nodes if n.get("sourceType") == "social"), None)
    if input_node is None and nodes:
        input_node = nodes[0]

    primary = sort_by_at([n for n in nodes if n.get("role") == "primary_evidence"])
    reports = sort_by_at([n for n in nodes if n.get("role") == "reports"])
    repeats = sort_by_at([n for n in nodes if n.get("role") == "repeats"])
    clarifies = sort_by_at([n for n in nodes if n.get("role") == "clarifies"])

    batches: list[list[dict[str, Any]]] = []
    if input_node:
        batches.append([input_node])
    if primary:
        batches.append(primary)
    if reports:
        batches.append(reports)
    for node in repeats:
        if input_node and node.get("id") == input_node.get("id"):
            continue
        batches.append([node])
    if clarifies:
        batches.append(clarifies)

    node_ids: set[str] = set()
    edge_ids: set[str] = set()
    milestone_ids: set[str] = set()
    accumulated_nodes: list[dict[str, Any]] = []
    accumulated_edges: list[dict[str, Any]] = []
    accumulated_milestones: list[dict[str, Any]] = []

    frames: list[dict[str, Any]] = [{"investigation": {**inv, "status": "queued"}}]

    def sync_graph() -> None:
        nonlocal accumulated_edges, accumulated_milestones
        for edge in edges:
            if (
                edge.get("id") in edge_ids
                or edge.get("fromId") not in node_ids
                or edge.get("toId") not in node_ids
            ):
                continue
            accumulated_edges.append(copy.deepcopy(edge))
            edge_ids.add(edge["id"])
        for milestone in milestones:
            if milestone.get("id") in milestone_ids:
                continue
            if not all(nid in node_ids for nid in milestone.get("nodeIds") or []):
                continue
            if not all(eid in edge_ids for eid in milestone.get("edgeIds") or []):
                continue
            accumulated_milestones.append(copy.deepcopy(milestone))
            milestone_ids.add(milestone["id"])

    for batch in batches:
        for node in batch:
            node_ids.add(node["id"])
        accumulated_nodes = [n for n in nodes if n["id"] in node_ids]
        sync_graph()
        frames.append(
            {
                "investigation": researching,
                "nodes": copy.deepcopy(accumulated_nodes),
                "edges": copy.deepcopy(accumulated_edges),
                "milestones": copy.deepcopy(accumulated_milestones),
                "reaction": {"status": "pending", "buckets": []},
                "conclusion": None,
            }
        )

    frames.append(
        {
            "investigation": researching,
            "nodes": copy.deepcopy(nodes),
            "edges": copy.deepcopy(edges),
            "milestones": copy.deepcopy(milestones),
            "reaction": EMPTY_REACTION,
            "conclusion": None,
        }
    )
    frames.append(
        {
            "investigation": {**inv, "status": "ready"},
            "nodes": copy.deepcopy(nodes),
            "edges": copy.deepcopy(edges),
            "milestones": copy.deepcopy(milestones),
            "reaction": copy.deepcopy(reaction),
            "conclusion": copy.deepcopy(conclusion),
        }
    )
    return frames


def materialize_frames(partials: list[dict[str, Any]]) -> list[dict[str, Any]]:
    if not partials:
        return []
    seed_inv = partials[0]["investigation"]
    current: dict[str, Any] = {
        "investigation": seed_inv,
        "nodes": [],
        "edges": [],
        "milestones": [],
        "reaction": {"status": "pending", "buckets": []},
        "conclusion": None,
    }
    out: list[dict[str, Any]] = []
    for patch in partials:
        current = {
            "investigation": patch.get("investigation", current["investigation"]),
            "nodes": patch.get("nodes", current["nodes"]),
            "edges": patch.get("edges", current["edges"]),
            "milestones": patch.get("milestones", current["milestones"]),
            "reaction": patch.get("reaction", current["reaction"]),
            "conclusion": patch.get("conclusion", current["conclusion"])
            if "conclusion" in patch
            else current["conclusion"],
        }
        out.append(copy.deepcopy(current))
    return out