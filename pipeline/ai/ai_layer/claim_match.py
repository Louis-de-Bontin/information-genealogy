"""Claim matching: token prefilter plus optional Grok classification."""

from __future__ import annotations

import json
import logging
import os
from dataclasses import dataclass
from typing import Any, Literal

from ai_layer.canonical_claim import canonicalize_claim, token_overlap_score
from ai_layer.grok_client import GrokUnavailable, complete_json, extract_model

log = logging.getLogger("ai_layer.match")

MatchKind = Literal["same", "variant", "unrelated", "url_hit"]

_MATCH_SCHEMA: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "required": ["relationship", "reason", "aspect"],
    "properties": {
        "relationship": {"type": "string", "enum": ["same", "variant", "unrelated"]},
        "reason": {"type": "string"},
        "aspect": {
            "type": "string",
            "enum": ["none", "number", "subject", "scope", "attribution", "date", "polarity", "other"],
        },
    },
}


@dataclass
class ClaimCandidate:
    investigation_id: str
    canonical_claim: str
    display_claim: str
    score: float


@dataclass
class ClaimMatchResult:
    relationship: Literal["same", "variant", "unrelated"]
    reason: str
    aspect: str
    matched_investigation_id: str | None
    matched_canonical: str | None
    candidate_claim: str | None


def matching_enabled() -> bool:
    raw = os.environ.get("MATCHING_ENABLED", "true").strip().lower()
    return raw not in {"0", "false", "no", "off"}


def prefilter_candidates(
    claim: str,
    pool: list[dict[str, Any]],
    *,
    limit: int = 5,
    min_score: float = 0.35,
) -> list[ClaimCandidate]:
    canonical = canonicalize_claim(claim)
    scored: list[ClaimCandidate] = []
    for item in pool:
        other = str(item.get("canonicalClaim") or item.get("claim") or "")
        if not other:
            continue
        score = token_overlap_score(canonical, other)
        if score < min_score:
            continue
        scored.append(
            ClaimCandidate(
                investigation_id=str(item["investigationId"]),
                canonical_claim=other,
                display_claim=str(item.get("displayClaim") or other),
                score=score,
            )
        )
    scored.sort(key=lambda c: (-c.score, c.investigation_id))
    return scored[:limit]


def classify_claim_match(
    new_claim: str,
    candidates: list[ClaimCandidate],
) -> ClaimMatchResult:
    if not candidates:
        return ClaimMatchResult("unrelated", "No similar investigations found.", "none", None, None, None)

    payload = {
        "new_claim": new_claim,
        "candidates": [
            {"id": c.investigation_id, "claim": c.display_claim, "canonical": c.canonical_claim}
            for c in candidates
        ],
    }
    system = (
        "You classify whether a new claim matches an existing traced investigation. "
        "same: same factual claim with wording changes only. "
        "variant: same topic but a material change (percent, subject, scope, attribution, date, polarity). "
        "unrelated: different claims. Pick the single best candidate id or none."
    )
    schema: dict[str, Any] = {
        "type": "object",
        "additionalProperties": False,
        "required": ["relationship", "reason", "aspect", "matched_id"],
        "properties": {
            **_MATCH_SCHEMA["properties"],
            "matched_id": {"type": ["string", "null"]},
        },
    }
    try:
        raw = complete_json(
            model=extract_model(),
            system=system,
            user=json.dumps(payload, ensure_ascii=False),
            schema_name="claim_match",
            schema=schema,
            max_completion_tokens=400,
        )
    except (GrokUnavailable, json.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
        log.warning("claim match Grok failed, treating as unrelated: %s", exc)
        return ClaimMatchResult("unrelated", "Matcher unavailable; starting a fresh trace.", "none", None, None, None)

    rel = str(raw.get("relationship") or "unrelated")
    if rel not in {"same", "variant", "unrelated"}:
        rel = "unrelated"
    matched_id = raw.get("matched_id")
    if matched_id is not None:
        matched_id = str(matched_id)
    if rel != "unrelated" and not any(c.investigation_id == matched_id for c in candidates):
        rel = "unrelated"
        matched_id = None
    pick = next((c for c in candidates if c.investigation_id == matched_id), None)
    return ClaimMatchResult(
        rel,  # type: ignore[arg-type]
        str(raw.get("reason") or "")[:400],
        str(raw.get("aspect") or "other"),
        matched_id,
        pick.canonical_claim if pick else None,
        pick.display_claim if pick else None,
    )