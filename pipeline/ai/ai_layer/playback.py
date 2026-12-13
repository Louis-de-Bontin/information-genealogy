"""Turn judged mentions into InvestigationPlayback (contracts/playback-contract.ts)."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from urllib.parse import urlparse

_SOCIAL_PLATFORMS = {
    "x",
    "twitter",
    "linkedin",
    "reddit",
    "facebook",
    "youtube",
    "instagram",
    "tiktok",
    "threads",
    "bluesky",
}


def sync_milestone_times(playback: dict[str, Any]) -> None:
    """Recompute milestone `at` from referenced nodes (needed after partial graph merges)."""
    nodes_by_id = {node["id"]: node for node in playback.get("nodes") or []}
    for milestone in playback.get("milestones") or []:
        node_times = [
            nodes_by_id[nid]["at"]
            for nid in milestone.get("nodeIds") or []
            if nid in nodes_by_id and isinstance(nodes_by_id[nid].get("at"), int)
        ]
        if not node_times or not isinstance(milestone.get("at"), int):
            continue
        kind = milestone.get("kind")
        milestone["at"] = min(node_times) if kind == "earliest_observed" else max(node_times)


def to_playback(
    exa_output: dict[str, Any],
    mentions: list[dict[str, Any]],
    judgments: list[Any],
) -> dict[str, Any]:
    """Map offline/Grok judgments onto the playback the frontend renders.

    Edge direction matches the contract: fromId is the later page, toId is the
    earlier page it cites or may derive from. Wording changes are milestones,
    not an edge type.
    """
    by_id = {mention["id"]: mention for mention in mentions}
    claim = str((exa_output.get("input") or {}).get("claim_text") or "").strip()
    nodes: list[dict[str, Any]] = []
    edges: list[dict[str, Any]] = []
    milestones: list[dict[str, Any]] = []
    origin_id: str | None = None

    for item in judgments:
        mention = by_id.get(item.id, {})
        at = _ms(item.published_at)
        role = _role(item)
        node = {
            "id": item.id,
            "sourceType": _source_type(mention),
            "publisher": _publisher(mention, item),
            "title": str(mention.get("title") or item.text or "Untitled"),
            "url": str(mention.get("url") or ""),
            "at": at,
            "dateBasis": "published" if at is not None else "unknown",
            "role": role,
            "excerpt": item.text,
        }
        nodes.append(node)
        if item.is_origin:
            origin_id = item.id
            if at is not None:
                milestones.append(
                    {
                        "id": f"ms-{item.id}-earliest",
                        "at": at,
                        "kind": "earliest_observed",
                        "title": "Earliest observed version",
                        "detail": item.text,
                        "nodeIds": [item.id],
                        "edgeIds": [],
                    }
                )
            continue
        if not item.parent_id:
            continue
        kind = _edge_kind(item)
        edge_id = f"e-{item.id}"
        edges.append(
            {
                "id": edge_id,
                "fromId": item.id,
                "toId": item.parent_id,
                "kind": kind,
                "evidence": {
                    "url": str(mention.get("url") or ""),
                    "quote": item.text,
                    "reason": item.evidence or "Wording and date place this page after its parent.",
                },
            }
        )
        if item.edge_type == "mutated-to" and at is not None:
            milestones.append(
                {
                    "id": f"ms-{item.id}-wording",
                    "at": at,
                    "kind": "wording_changed",
                    "title": _wording_title(item, claim=claim),
                    "detail": item.text,
                    "nodeIds": [item.parent_id, item.id],
                    "edgeIds": [edge_id],
                }
            )
        if role == "clarifies" and at is not None:
            milestones.append(
                {
                    "id": f"ms-{item.id}-correction",
                    "at": at,
                    "kind": "correction",
                    "title": "Later page questions the earlier wording",
                    "detail": item.text,
                    "nodeIds": [item.parent_id, item.id],
                    "edgeIds": [edge_id],
                }
            )

    by_id = {node["id"]: node for node in nodes}
    for milestone in milestones:
        times = [
            by_id[nid]["at"]
            for nid in milestone.get("nodeIds") or []
            if nid in by_id and isinstance(by_id[nid].get("at"), int)
        ]
        if times:
            if milestone["kind"] == "earliest_observed":
                milestone["at"] = min(times)
            else:
                milestone["at"] = max(times)

    dated = [node["at"] for node in nodes if isinstance(node["at"], int)]
    as_of = max(dated) if dated else int(datetime.now().timestamp() * 1000)
    conclusion, status = _conclusion_from_roles(judgments, edges, origin_id, as_of)

    slug = _slug(claim) or "investigation"
    return {
        "investigation": {
            "id": slug,
            "question": claim or "Where did this claim start?",
            "claim": claim or None,
            "status": status,
        },
        "nodes": nodes,
        "edges": edges,
        "milestones": milestones,
        "reaction": {"status": "unavailable", "buckets": []},
        "conclusion": conclusion,
    }


def _role(item: Any) -> str:
    if item.is_origin:
        return "primary_evidence"
    if item.stance == "questions_or_debunks":
        return "clarifies"
    if item.edge_type == "mutated-to" or str(item.cluster_id).startswith("c_mutated"):
        return "reports"
    if item.edge_type == "derived-from":
        return "reports"
    return "repeats"


def _edge_kind(item: Any) -> str:
    if item.edge_type == "mutated-to" or item.edge_type == "similar-to":
        return "possible_derivation"
    if item.stance == "questions_or_debunks":
        return "corrects"
    if item.edge_type == "derived-from":
        return "cites"
    return "quotes"


def _conclusion_from_roles(
    judgments: list[Any],
    edges: list[dict[str, Any]],
    origin_id: str | None,
    as_of: int,
) -> tuple[dict[str, Any] | None, str]:
    if not judgments:
        return None, "researching"
    mutated = [edge for edge in edges if edge["kind"] == "possible_derivation"]
    evidence_ids = [origin_id] if origin_id else []
    for edge in mutated[:2]:
        if edge["fromId"] not in evidence_ids:
            evidence_ids.append(edge["fromId"])

    debunks = [item for item in judgments if item.stance == "questions_or_debunks"]
    independent = [
        item
        for item in judgments
        if item.is_origin or item.independence == "independent" or item.stance == "reports_original"
    ]
    if debunks and not independent:
        assessment = "contradicted"
        summary = "Later pages reject the claim and no independent supporting source appears in this set."
    elif debunks:
        assessment = "mixed"
        summary = "Some pages reject the claim while others repeat or report it with different wording."
    elif mutated:
        assessment = "mixed"
        summary = "Later pages changed the wording or scope of the claim."
    elif len(independent) < 1:
        assessment = "unresolved"
        summary = "No independent source in this result set can anchor the claim."
    elif len(independent) == 1 and all(
        item.stance == "repeats_as_fact" for item in judgments if not item.is_origin
    ):
        assessment = "unresolved"
        summary = "Pages repeat the claim. An independent origin is not confirmed beyond the earliest page."
    else:
        assessment = "supported"
        summary = "The traced pages include independent reporting that backs the claim as stated, with limits in the excerpts."

    unresolved: list[str] = []
    if assessment == "unresolved":
        unresolved.append("Whether later pages measured this themselves.")
    return (
        {
            "asOf": as_of,
            "assessment": assessment,
            "summary": summary,
            "evidenceNodeIds": evidence_ids,
            "unresolved": unresolved,
        },
        "ready",
    )


def _wording_title(item: Any, *, claim: str = "") -> str:
    from ai_layer.plan import _is_demo_claim

    text = item.text.lower()
    if _is_demo_claim(claim) and "new study" in text:
        return 'Publishers\' own numbers became "a new study"'
    return "The wording changed from the earlier page"


def _source_type(mention: dict[str, Any]) -> str:
    platform = str(mention.get("platform") or "").lower()
    if platform in _SOCIAL_PLATFORMS:
        return "social"
    return "news"


def _publisher(mention: dict[str, Any], item: Any) -> str:
    domain = mention.get("domain")
    if isinstance(domain, str) and domain.strip():
        return domain.strip()
    url = str(mention.get("url") or "")
    host = urlparse(url).hostname
    if host:
        return host.removeprefix("www.")
    source = getattr(item, "source_name", None)
    return source or "unknown"


def _ms(value: str | None) -> int | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return int(parsed.timestamp() * 1000)


def skeleton_playback_from_export(
    exa_output: dict[str, Any],
    *,
    investigation_id: str,
    question: str,
) -> dict[str, Any]:
    """Early graph while the judge runs: claim text plus Exa pages as researching nodes."""
    from ai_layer.engine import extract_quote, mention_published_at, select_mentions

    claim = str((exa_output.get("input") or {}).get("claim_text") or question).strip()
    mentions = select_mentions(exa_output)
    nodes: list[dict[str, Any]] = []
    origin_id = (exa_output.get("origin_candidate") or {}).get("mention_id")
    for mention in mentions:
        at = _ms(mention_published_at(mention))
        role = "primary_evidence" if mention.get("id") == origin_id else "repeats"
        nodes.append(
            {
                "id": str(mention["id"]),
                "sourceType": _source_type(mention),
                "publisher": _publisher(mention, mention),
                "title": str(mention.get("title") or "Untitled"),
                "url": str(mention.get("url") or ""),
                "at": at,
                "dateBasis": "published" if at is not None else "unknown",
                "role": role,
                "excerpt": extract_quote(mention, claim),
            }
        )
    return {
        "investigation": {
            "id": investigation_id,
            "question": question,
            "claim": claim or None,
            "status": "researching",
        },
        "nodes": nodes,
        "edges": [],
        "milestones": [],
        "reaction": {"status": "pending", "buckets": []},
        "conclusion": None,
    }


def skeleton_playback_from_export(
    exa_output: dict[str, Any],
    *,
    investigation_id: str,
    question: str,
) -> dict[str, Any]:
    """Early graph while the judge runs: claim text plus Exa pages as researching nodes."""
    from ai_layer.engine import extract_quote, mention_published_at, select_mentions

    claim = str((exa_output.get("input") or {}).get("claim_text") or question).strip()
    mentions = select_mentions(exa_output)
    nodes: list[dict[str, Any]] = []
    origin_id = (exa_output.get("origin_candidate") or {}).get("mention_id")
    for mention in mentions:
        at = _ms(mention_published_at(mention))
        role = "primary_evidence" if mention.get("id") == origin_id else "repeats"
        nodes.append(
            {
                "id": str(mention["id"]),
                "sourceType": _source_type(mention),
                "publisher": str(mention.get("domain") or "unknown"),
                "title": str(mention.get("title") or "Untitled"),
                "url": str(mention.get("url") or ""),
                "at": at,
                "dateBasis": "published" if at is not None else "unknown",
                "role": role,
                "excerpt": extract_quote(mention, claim),
            }
        )
    return {
        "investigation": {
            "id": investigation_id,
            "question": question,
            "claim": claim or None,
            "status": "researching",
        },
        "nodes": nodes,
        "edges": [],
        "milestones": [],
        "reaction": {"status": "pending", "buckets": []},
        "conclusion": None,
    }


def _slug(claim: str) -> str:
    chars = [ch.lower() if ch.isalnum() else "-" for ch in claim[:48]]
    slug = "".join(chars).strip("-")
    while "--" in slug:
        slug = slug.replace("--", "-")
    return slug
