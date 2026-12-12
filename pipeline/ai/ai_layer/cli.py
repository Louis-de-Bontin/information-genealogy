"""CLI: query plan, graph build, and the cached D1 demo graph."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from ai_layer.checks import validate_graph
from ai_layer.demo_input import load_demo_exa
from ai_layer.engine import build_graph_result
from ai_layer.paths import PLAYBACK_PATH
from ai_layer.plan import query_plan


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="ai_layer", description="Claim engine: Exa plan and graph JSON.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    plan = sub.add_parser("plan", help="Print the Exa query plan for a claim or URL.")
    plan.add_argument("claim", help="Claim text or http(s) URL.")
    plan.add_argument("--cache-mode", default="normal", choices=["normal", "offline"])
    plan.add_argument("--synthesis", action="store_true", help="Add the optional Exa synthesis call.")
    plan.add_argument(
        "--snapshot-as-of",
        default=None,
        help="Ignored in v1 (D14). Exa Snapshot API is out of scope.",
    )

    build = sub.add_parser("build", help="Turn an Exa export into InvestigationPlayback JSON.")
    build.add_argument("exa_json", type=Path)
    build.add_argument("-o", "--output", type=Path, default=None)
    build.add_argument("--judge", default="offline", choices=["offline", "grok"])

    demo = sub.add_parser("demo", help="Write InvestigationPlayback from the trimmed Exa example.")
    demo.add_argument("-o", "--output", type=Path, default=PLAYBACK_PATH)
    demo.add_argument("--judge", default="offline", choices=["offline", "grok"])

    args = parser.parse_args(argv)
    if args.cmd == "plan":
        planned = query_plan(
            args.claim,
            cache_mode=args.cache_mode,
            include_synthesis=args.synthesis,
            snapshot_as_of=args.snapshot_as_of,
        )
        json.dump(planned.model_dump(), sys.stdout, indent=2)
        sys.stdout.write("\n")
        return 0

    if args.cmd == "demo":
        exa = load_demo_exa()
        output = args.output
    else:
        exa = json.loads(args.exa_json.read_text(encoding="utf-8"))
        output = args.output

    result = build_graph_result(exa, judge=args.judge)
    for warning in result.warnings:
        print(warning, file=sys.stderr)
    errors = validate_graph(result.graph)
    if errors:
        for line in errors:
            print(line, file=sys.stderr)
        print(f"{len(errors)} error(s)", file=sys.stderr)
        return 1

    encoded = json.dumps(result.graph, indent=2, ensure_ascii=False) + "\n"
    if output is None:
        sys.stdout.write(encoded)
    else:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(encoded, encoding="utf-8")
        print(
            f"Wrote {output} ({len(result.graph['nodes'])} nodes, judge={result.judge})",
            file=sys.stderr,
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
