"""Schema plus the graph rules the JSON Schema does not check."""

from __future__ import annotations

import json
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker

from ai_layer.paths import GRAPH_SCHEMA_PATH

_validator: Draft202012Validator | None = None


def _get_validator() -> Draft202012Validator:
    global _validator
    if _validator is None:
        schema = json.loads(GRAPH_SCHEMA_PATH.read_text(encoding="utf-8"))
        _validator = Draft202012Validator(schema, format_checker=FormatChecker())
    return _validator


def validate_graph(graph: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    for error in sorted(_get_validator().iter_errors(graph), key=lambda item: list(item.path)):
        path = "/".join(map(str, error.path)) or "<root>"
        errors.append(f"{path}: {error.message}")

    nodes = graph.get("nodes") or []
    edges = graph.get("edges") or []
    summary = graph.get("summary") or {}
    if not isinstance(nodes, list) or not isinstance(edges, list) or not isinstance(summary, dict):
        return errors

    ids = [node.get("id") for node in nodes if isinstance(node, dict)]
    if len(ids) != len(set(ids)):
        errors.append("nodes: duplicate id")
    id_set = set(ids)
    by_id = {node.get("id"): node for node in nodes if isinstance(node, dict)}

    origins = [node for node in nodes if isinstance(node, dict) and node.get("is_origin")]
    origin_id = summary.get("origin_node_id")
    if len(origins) > 1:
        errors.append("nodes: more than one is_origin")
    if origin_id is None and origins:
        errors.append("summary: origin_node_id is null while a node is_origin")
    if origin_id is not None:
        if origin_id not in id_set:
            errors.append("summary: origin_node_id is not a node")
        elif not by_id[origin_id].get("is_origin"):
            errors.append("summary: origin_node_id is not marked is_origin")
        if len(origins) != 1:
            errors.append("summary: origin_node_id set but is_origin count is not 1")

    independent = sum(1 for node in nodes if isinstance(node, dict) and node.get("independence") == "independent")
    repetition = sum(1 for node in nodes if isinstance(node, dict) and node.get("independence") == "repetition")
    if summary.get("independent_count") != independent:
        errors.append("summary: independent_count does not match nodes")
    if summary.get("repetition_count") != repetition:
        errors.append("summary: repetition_count does not match nodes")

    edge_ids = []
    mutated_ids = set()
    for edge in edges:
        if not isinstance(edge, dict):
            errors.append("edges: item is not an object")
            continue
        edge_ids.append(edge.get("id"))
        source = edge.get("source")
        target = edge.get("target")
        if source not in id_set or target not in id_set:
            errors.append(f"edges/{edge.get('id')}: endpoint is not a node")
            continue
        if source == target:
            errors.append(f"edges/{edge.get('id')}: source and target are the same node")
        source_at = by_id[source].get("published_at")
        target_at = by_id[target].get("published_at")
        if source_at and target_at and str(source_at) > str(target_at):
            errors.append(f"edges/{edge.get('id')}: source is later than target")
        if edge.get("type") == "mutated-to":
            mutated_ids.add(edge.get("id"))
            diff = edge.get("diff")
            if not isinstance(diff, dict) or not diff.get("before") or not diff.get("after"):
                errors.append(f"edges/{edge.get('id')}: mutated-to needs diff.before and diff.after")
        elif edge.get("diff") is not None:
            errors.append(f"edges/{edge.get('id')}: diff must be null unless type is mutated-to")

    if len(edge_ids) != len(set(edge_ids)):
        errors.append("edges: duplicate id")

    for item in summary.get("key_mutations") or []:
        if not isinstance(item, dict):
            continue
        edge_id = item.get("edge_id")
        if edge_id not in mutated_ids:
            errors.append(f"summary/key_mutations: {edge_id} is not a mutated-to edge")

    return errors
