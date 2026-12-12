#!/usr/bin/env python3
"""Validate provenance graph JSON against graph-contract.json plus semantic rules.

Usage:
  python validate_graph.py [graph.json ...] [--contract contracts/graph-contract.json]
Default graphs: all *.json directly under data/cache/ (repo root).
Exit 0 = valid, 1 = invalid. Needs: pip install jsonschema
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

REPO_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_CONTRACT = REPO_ROOT / "contracts" / "graph-contract.json"
DEFAULT_CACHE = REPO_ROOT / "data" / "cache"


def check(graph: dict, schema: dict) -> list[str]:
    errs: list[str] = []
    for e in Draft202012Validator(schema, format_checker=FormatChecker()).iter_errors(graph):
        errs.append(f"schema {list(e.path)}: {e.message}")
    nodes = {n["id"]: n for n in graph.get("nodes", []) if isinstance(n, dict) and "id" in n}
    if len(nodes) != len(graph.get("nodes", [])):
        errs.append("duplicate or missing node ids")
    edge_ids: set[str] = set()
    for ed in graph.get("edges", []):
        eid = ed.get("id")
        if eid in edge_ids:
            errs.append(f"duplicate edge id {eid}")
        edge_ids.add(eid)
        s, t = nodes.get(ed.get("source")), nodes.get(ed.get("target"))
        if s is None or t is None:
            errs.append(f"edge {eid}: endpoint not in nodes")
            continue
        if s["published_at"] and t["published_at"] and s["published_at"] > t["published_at"]:
            errs.append(
                f"edge {eid}: source is later than target ({s['published_at']} > {t['published_at']})"
            )
        if ed.get("type") == "mutated-to" and not isinstance(ed.get("diff"), dict):
            errs.append(f"edge {eid}: mutated-to needs diff {{before, after}}")
        if ed.get("type") != "mutated-to" and ed.get("diff") is not None:
            errs.append(f"edge {eid}: diff must be null unless mutated-to")
    origins = [n["id"] for n in nodes.values() if n.get("is_origin")]
    summ = graph.get("summary", {})
    if len(origins) > 1:
        errs.append(f"more than one origin node: {origins}")
    if summ.get("origin_node_id") != (origins[0] if origins else None):
        errs.append(
            f"summary.origin_node_id {summ.get('origin_node_id')} does not match is_origin nodes {origins}"
        )
    for key, val in (("independent_count", "independent"), ("repetition_count", "repetition")):
        got = sum(1 for n in nodes.values() if n.get("independence") == val)
        if summ.get(key) != got:
            errs.append(f"summary.{key} is {summ.get(key)} but nodes say {got}")
    by_id = {e.get("id"): e for e in graph.get("edges", [])}
    for km in summ.get("key_mutations", []):
        if by_id.get(km.get("edge_id"), {}).get("type") != "mutated-to":
            errs.append(f"key_mutations edge {km.get('edge_id')} is not a mutated-to edge")
    return errs


def validate_file(path: Path, schema: dict) -> list[str]:
    graph = json.loads(path.read_text(encoding="utf-8"))
    return [f"{path}: {msg}" for msg in check(graph, schema)]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("graphs", nargs="*", type=Path, help="Graph JSON files")
    ap.add_argument("--contract", type=Path, default=DEFAULT_CONTRACT)
    args = ap.parse_args(argv)

    if not args.contract.is_file():
        print(f"Contract not found: {args.contract}", file=sys.stderr)
        return 1

    schema = json.loads(args.contract.read_text(encoding="utf-8"))
    paths = args.graphs or sorted(DEFAULT_CACHE.glob("*.json"))
    if not paths:
        print("No graph JSON files to validate", file=sys.stderr)
        return 1

    all_errs: list[str] = []
    for p in paths:
        if not p.is_file():
            all_errs.append(f"{p}: not found")
            continue
        all_errs.extend(validate_file(p, schema))

    if all_errs:
        for e in all_errs:
            print("ERROR", e, file=sys.stderr)
        print(f"{len(all_errs)} errors", file=sys.stderr)
        return 1

    print(f"OK: {len(paths)} file(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())