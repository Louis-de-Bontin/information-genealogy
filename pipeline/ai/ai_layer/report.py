"""Human-readable Markdown for one `exa` run.

The playback JSON stays the contract. This report is a scan of that playback
plus the Exa export: verdict, origin, timeline, edges, and which searches ran.
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

_HIGHLIGHT_LIMIT = 140
_TITLE_LIMIT = 72
_EXCERPT_LIMIT = 320
_DROPPED_LIMIT = 8


def report_slug(claim: str) -> str:
    chars = [ch.lower() if ch.isalnum() else "-" for ch in claim[:48]]
    slug = "".join(chars).strip("-")
    while "--" in slug:
        slug = slug.replace("--", "-")
    return slug or "exa-report"


def default_report_path(claim: str) -> Path:
    """`--md` with no path writes this file in the current directory."""
    return Path("reports") / f"{report_slug(claim)}.md"


def render_report(
    graph: dict[str, Any],
    export: dict[str, Any] | None,
    *,
    mode: str,
    judge: str,
) -> str:
    export = export or {}
    nodes = list(graph.get("nodes") or [])
    edges = list(graph.get("edges") or [])
    by_id = {str(node.get("id")): node for node in nodes}
    claim = _claim(graph, export)
    lines = [
        f"# { _one(claim, 120) }",
        "",
        f"- Claim: {claim}",
        f"- Mode: {mode}",
        f"- Date: {_run_date(export)}",
        f"- Judge: {judge}",
        "",
        _counts_line(graph, export),
        "",
        "## Verdict",
        "",
        _verdict(graph),
        "",
        "## Origin",
        "",
        _origin(nodes),
        "",
        "## Timeline",
        "",
        _timeline_table(nodes),
        "",
        "## Relationships",
        "",
        _edges(edges, by_id),
        "",
        "## Searches",
        "",
        _searches(export, by_id),
        "",
    ]
    return "\n".join(lines)


def _claim(graph: dict[str, Any], export: dict[str, Any]) -> str:
    payload = export.get("input") or {}
    claim = payload.get("claim_text") or payload.get("raw")
    if not claim:
        claim = (graph.get("investigation") or {}).get("claim")
    text = str(claim or "").strip()
    return text or "Untitled claim"


def _run_date(export: dict[str, Any]) -> str:
    raw = export.get("generated_at")
    parsed = _parse_time(str(raw)) if raw else None
    if parsed is None:
        parsed = datetime.now(timezone.utc)
    return parsed.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def _parse_time(value: str) -> datetime | None:
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


def _counts_line(graph: dict[str, Any], export: dict[str, Any]) -> str:
    nodes = graph.get("nodes") or []
    edges = graph.get("edges") or []
    milestones = graph.get("milestones") or []
    mentions = export.get("mentions") or []
    searches = export.get("searches") or []
    kept = {str(node.get("id")) for node in nodes}
    dropped = sum(1 for mention in mentions if str(mention.get("id")) not in kept)
    return (
        f"{len(nodes)} nodes, {len(edges)} edges, {len(milestones)} milestones. "
        f"{len(searches)} searches, {len(mentions)} mentions, {dropped} not used in the graph."
    )


def _verdict(graph: dict[str, Any]) -> str:
    conclusion = graph.get("conclusion") or {}
    status = str((graph.get("investigation") or {}).get("status") or "")
    parts: list[str] = []
    if conclusion:
        assessment = str(conclusion.get("assessment") or "unresolved")
        summary = _one(str(conclusion.get("summary") or ""), 400)
        parts.append(f"**{assessment}.** {summary}".rstrip())
        unresolved = [str(item) for item in conclusion.get("unresolved") or [] if str(item).strip()]
        if unresolved:
            parts.append("")
            parts.append("Still open: " + "; ".join(_one(item, 160) for item in unresolved))
    elif status:
        parts.append(f"Status: {status}. No conclusion yet.")
    else:
        parts.append("No conclusion yet.")
    milestones = list(graph.get("milestones") or [])
    if milestones:
        parts.append("")
        for milestone in sorted(milestones, key=lambda item: item.get("at") or 0):
            when = _date(milestone.get("at"))
            title = _one(str(milestone.get("title") or milestone.get("kind") or "Milestone"), 120)
            detail = _one(str(milestone.get("detail") or ""), 160)
            line = f"- {when}. {title}."
            if detail:
                line += f" {detail}"
            parts.append(line)
    return "\n".join(parts)


def _origin(nodes: list[dict[str, Any]]) -> str:
    origin = next((node for node in nodes if node.get("role") == "primary_evidence"), None)
    if origin is None:
        return "No primary evidence node."
    title = _one(str(origin.get("title") or "Untitled"), _TITLE_LIMIT)
    url = str(origin.get("url") or "")
    linked = f"[{title}]({url})" if url else title
    source = str(origin.get("publisher") or "unknown")
    when = _date(origin.get("at"))
    excerpt = _one(str(origin.get("excerpt") or ""), _EXCERPT_LIMIT)
    lines = [
        linked,
        "",
        f"{source}, {when}. Role: primary_evidence.",
    ]
    if excerpt:
        lines.extend(["", excerpt])
    return "\n".join(lines)


def _timeline_table(nodes: list[dict[str, Any]]) -> str:
    if not nodes:
        return "No nodes."
    ordered = sorted(nodes, key=lambda node: (node.get("at") is None, node.get("at") or 0))
    rows = [
        "| Date | Role | Source | Title | Highlight |",
        "|---|---|---|---|---|",
    ]
    for node in ordered:
        title = _one(str(node.get("title") or "Untitled"), _TITLE_LIMIT)
        url = str(node.get("url") or "")
        linked = f"[{title}]({url})" if url else title
        rows.append(
            "| "
            + " | ".join(
                [
                    _cell(_date(node.get("at")), 20),
                    _cell(str(node.get("role") or ""), 24),
                    _cell(str(node.get("publisher") or ""), 40),
                    linked.replace("|", "\\|"),
                    _cell(str(node.get("excerpt") or ""), _HIGHLIGHT_LIMIT),
                ]
            )
            + " |"
        )
    return "\n".join(rows)


def _edges(edges: list[dict[str, Any]], by_id: dict[str, dict[str, Any]]) -> str:
    if not edges:
        return "No edges."
    lines = []
    ordered = sorted(
        edges,
        key=lambda edge: (
            (by_id.get(str(edge.get("fromId"))) or {}).get("at") is None,
            (by_id.get(str(edge.get("fromId"))) or {}).get("at") or 0,
            str(edge.get("id") or ""),
        ),
    )
    for edge in ordered:
        left = _node_label(by_id.get(str(edge.get("fromId"))))
        right = _node_label(by_id.get(str(edge.get("toId"))))
        kind = str(edge.get("kind") or "related")
        lines.append(f"- {left} -> {kind} -> {right}")
    return "\n".join(lines)


def _searches(export: dict[str, Any], by_id: dict[str, dict[str, Any]]) -> str:
    searches = list(export.get("searches") or [])
    mentions = list(export.get("mentions") or [])
    if not searches and not mentions:
        return "No Exa searches were run."
    lines: list[str] = []
    if searches:
        lines.extend(
            [
                "| Search | Role | Returned | Window |",
                "|---|---|---|---|",
            ]
        )
        for search in searches:
            params = search.get("params") or {}
            window = _window(params.get("startPublishedDate"), params.get("endPublishedDate"))
            lines.append(
                "| "
                + " | ".join(
                    [
                        _cell(str(search.get("id") or ""), 12),
                        _cell(str(search.get("role") or ""), 24),
                        _cell(str(search.get("num_results") if search.get("num_results") is not None else ""), 8),
                        _cell(window, 48),
                    ]
                )
                + " |"
            )
        lines.append("")
    kept = set(by_id)
    dropped = [mention for mention in mentions if str(mention.get("id")) not in kept]
    lines.append(f"{len(mentions)} mentions. {len(dropped)} not used in the graph.")
    if not dropped:
        return "\n".join(lines)
    lines.append("")
    shown = dropped[:_DROPPED_LIMIT]
    for mention in shown:
        label = _one(str(mention.get("title") or mention.get("url") or mention.get("id")), 80)
        source = str(mention.get("domain") or "")
        reason = _drop_reason(mention)
        suffix = f" ({source})" if source else ""
        lines.append(f"- {label}{suffix}: {reason}")
    remaining = len(dropped) - len(shown)
    if remaining:
        lines.append(f"- and {remaining} more")
    return "\n".join(lines)


def _drop_reason(mention: dict[str, Any]) -> str:
    if mention.get("claim_figure_match") is False:
        return "claim figure not in the passage"
    if mention.get("date_quality") == "suspect_url_year_mismatch":
        return "publication date disagrees with the URL year"
    return "not selected for the graph"


def _window(start: Any, end: Any) -> str:
    if start and end:
        return f"{_short_date(start)} to {_short_date(end)}"
    if start:
        return f"from {_short_date(start)}"
    if end:
        return f"until {_short_date(end)}"
    return "none"


def _short_date(value: Any) -> str:
    text = str(value)
    return text[:10] if len(text) >= 10 else text


def _node_label(node: dict[str, Any] | None) -> str:
    if not node:
        return "unknown page"
    return _one(str(node.get("title") or node.get("publisher") or node.get("id") or "Untitled"), _TITLE_LIMIT)


def _date(at: Any) -> str:
    if not isinstance(at, int):
        return "undated"
    return datetime.fromtimestamp(at / 1000, tz=timezone.utc).strftime("%Y-%m-%d")


def _one(text: str, limit: int) -> str:
    collapsed = " ".join(text.split())
    if len(collapsed) <= limit:
        return collapsed
    return collapsed[: limit - 3].rstrip() + "..."


def _cell(text: str, limit: int) -> str:
    return _one(text, limit).replace("|", "\\|")
