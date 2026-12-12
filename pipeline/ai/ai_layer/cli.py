"""CLI: query plan, graph build, and the cached D1 demo graph."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from ai_layer.checks import validate_graph
from ai_layer.demo_input import load_demo_exa
from ai_layer.engine import build_graph_result
from ai_layer.exa_client import ExaNotConfigured
from ai_layer.exa_flow import investigate_with_exa
from ai_layer.paths import PLAYBACK_PATH
from ai_layer.plan import query_plan
from ai_layer.report import default_report_path, render_report


def _print_summary(graph: dict, *, export: dict | None, judge: str, mode: str | None) -> None:
    """One line of counts, then role, title, and URL for each node. Stderr, so JSON on stdout stays intact."""
    nodes = graph.get("nodes") or []
    edges = graph.get("edges") or []
    milestones = graph.get("milestones") or []
    bits = [
        f"{len(nodes)} nodes",
        f"{len(edges)} edges",
        f"{len(milestones)} milestones",
        f"judge={judge}",
    ]
    if mode:
        bits.append(f"mode={mode}")
    if export is not None:
        bits.append(f"{len(export.get('searches') or [])} searches")
        bits.append(f"{len(export.get('mentions') or [])} mentions")
    print(", ".join(bits), file=sys.stderr)
    roles: dict[str, int] = {}
    for node in nodes:
        role = str(node.get("role") or "")
        roles[role] = roles.get(role, 0) + 1
    if roles:
        print(
            "roles: " + ", ".join(f"{role} {roles[role]}" for role in sorted(roles)),
            file=sys.stderr,
        )
    for node in nodes:
        print(f"{node.get('role')}\t{node.get('title')}\t{node.get('url')}", file=sys.stderr)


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

    exa_cmd = sub.add_parser(
        "exa",
        help="Run Exa and write InvestigationPlayback. Mock when EXA_API_KEY is unset.",
    )
    exa_cmd.add_argument("claim", help="Claim text or http(s) URL.")
    exa_cmd.add_argument("--mode", choices=["mock", "live"], default=None)
    exa_cmd.add_argument("-o", "--output", type=Path, default=None)
    exa_cmd.add_argument(
        "--exa-out",
        type=Path,
        default=None,
        help="Also write the exa_layer_contract JSON built from the Exa results.",
    )
    exa_cmd.add_argument("--judge", default="offline", choices=["offline", "grok"])
    exa_cmd.add_argument(
        "--summary",
        action="store_true",
        help="Print each node's role, title, and URL to stderr.",
    )
    exa_cmd.add_argument(
        "--md",
        nargs="?",
        const="",
        default=None,
        metavar="PATH",
        help="Write a Markdown report. With no path, writes reports/<slug>.md in the current directory.",
    )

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

    export = None
    mode = None
    if args.cmd == "exa":
        try:
            run = investigate_with_exa(args.claim, mode=args.mode, judge=args.judge)
        except (ExaNotConfigured, ValueError) as exc:
            print(str(exc), file=sys.stderr)
            return 1
        export = run.export
        mode = run.mode
        for warning in run.export.get("warnings") or []:
            print(warning, file=sys.stderr)
        if args.exa_out is not None:
            args.exa_out.parent.mkdir(parents=True, exist_ok=True)
            args.exa_out.write_text(
                json.dumps(run.export, indent=2, ensure_ascii=False) + "\n",
                encoding="utf-8",
            )
            print(f"Wrote {args.exa_out} (mode={run.mode})", file=sys.stderr)
        result = run.result
        output = args.output
    elif args.cmd == "demo":
        exa = load_demo_exa()
        output = args.output
        result = build_graph_result(exa, judge=args.judge)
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
    md_arg = getattr(args, "md", None)
    if output is None and md_arg is None:
        sys.stdout.write(encoded)
    elif output is not None:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(encoded, encoding="utf-8")
        print(
            "Wrote "
            f"{output} ({len(result.graph['nodes'])} nodes, "
            f"{len(result.graph['edges'])} edges, "
            f"{len(result.graph['milestones'])} milestones, judge={result.judge})",
            file=sys.stderr,
        )
    if md_arg is not None:
        claim = args.claim if args.cmd == "exa" else ""
        report_path = default_report_path(claim) if md_arg == "" else Path(md_arg)
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(
            render_report(result.graph, export, mode=mode or "offline", judge=result.judge),
            encoding="utf-8",
        )
        print(f"Wrote {report_path}", file=sys.stderr)
    if getattr(args, "summary", False):
        _print_summary(result.graph, export=export, judge=result.judge, mode=mode)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
