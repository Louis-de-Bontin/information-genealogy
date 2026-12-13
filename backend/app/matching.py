"""Investigation matching before Exa (URL index + claim classification)."""

from __future__ import annotations

import json
import logging
import os
import time
from pathlib import Path
from typing import Any, Literal

from ai_layer.canonical_claim import canonicalize_claim, token_overlap_score
from ai_layer.claim_match import (
    ClaimCandidate,
    ClaimMatchResult,
    classify_claim_match,
    matching_enabled,
    prefilter_candidates,
)
from ai_layer.url_normalize import looks_like_url, normalize_url

log = logging.getLogger("backend.match")

_REPO_ROOT = Path(__file__).resolve().parents[2]
_RUNS_DIR = _REPO_ROOT / "data" / "cache" / "runs"
_MATCH_TIMEOUT_S = 5.0

MatchKind = Literal["fresh", "url_hit", "same", "variant", "unrelated", "skipped"]


def _extract_claim(text: str) -> str:
    if looks_like_url(text):
        from ai_layer.exa_client import ExaClient

        client = ExaClient(mode="mock")
        try:
            contents = client.get_contents([text])
            page = next(iter(contents.get("results") or []), None)
            if page:
                title = str(page.get("title") or "").strip()
                if title:
                    return title
        except Exception:
            pass
        return text
    return text.strip()


def _local_claim_pool() -> list[dict[str, Any]]:
    pool: list[dict[str, Any]] = []
    if not _RUNS_DIR.is_dir():
        return pool
    for path in _RUNS_DIR.glob("*.json"):
        try:
            saved = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        playback = saved.get("playback") or {}
        inv = playback.get("investigation") or {}
        if inv.get("status") != "ready":
            continue
        claim = inv.get("claim") or saved.get("input") or ""
        pool.append(
            {
                "investigationId": path.stem,
                "canonicalClaim": canonicalize_claim(str(claim)),
                "displayClaim": str(claim),
                "playback": playback,
            }
        )
    return pool


def _local_url_lookup(url: str) -> dict[str, Any] | None:
    key = normalize_url(url)
    for item in _local_claim_pool():
        for node in (item.get("playback") or {}).get("nodes") or []:
            if normalize_url(str(node.get("url") or "")) == key:
                return {
                    "investigationId": item["investigationId"],
                    "nodeId": node["id"],
                    "url": key,
                    "playback": item["playback"],
                }
    return None


def match_input(
    raw_input: str,
    *,
    convex_client: Any | None = None,
) -> dict[str, Any]:
    """Return a match envelope. Never raises; times out logically at MATCH_TIMEOUT_S."""
    started = time.monotonic()
    trimmed = raw_input.strip()
    if not trimmed or not matching_enabled():
        return {"kind": "skipped", "reason": "matching disabled"}

    def time_left() -> float:
        return _MATCH_TIMEOUT_S - (time.monotonic() - started)

    if looks_like_url(trimmed) and time_left() > 0:
        key = normalize_url(trimmed)
        hit: dict[str, Any] | None = None
        if convex_client is not None:
            try:
                hit = convex_client.query("investigations:lookupNodeUrl", {"url": key})
            except Exception as exc:
                log.warning("Convex URL lookup failed: %s", exc)
        if hit is None:
            hit = _local_url_lookup(trimmed)
        if hit:
            return {
                "kind": "url_hit",
                "investigationId": hit.get("investigationId"),
                "nodeId": hit.get("nodeId"),
                "url": key,
                "playback": hit.get("playback"),
                "reason": "This page URL is already in a traced graph.",
            }

    if time_left() <= 0:
        return {"kind": "fresh", "reason": "match timeout"}

    claim = _extract_claim(trimmed)

    canonical = canonicalize_claim(claim)
    pool: list[dict[str, Any]] = []
    if convex_client is not None:
        try:
            rows = convex_client.query("investigations:listClaimCandidates", {"claim": claim})
            for row in rows or []:
                pool.append(
                    {
                        "investigationId": row["investigationId"],
                        "canonicalClaim": row.get("canonicalClaim") or canonical,
                        "displayClaim": row.get("displayClaim") or claim,
                    }
                )
        except Exception as exc:
            log.warning("Convex claim candidates failed: %s", exc)
    if not pool:
        pool = [
            {
                "investigationId": p["investigationId"],
                "canonicalClaim": p["canonicalClaim"],
                "displayClaim": p["displayClaim"],
            }
            for p in _local_claim_pool()
            if token_overlap_score(canonical, p["canonicalClaim"]) >= 0.35
        ]

    candidates = prefilter_candidates(claim, pool, limit=5)
    if not candidates or time_left() <= 0:
        return {"kind": "fresh", "claim": claim, "canonicalClaim": canonical}

    result: ClaimMatchResult = classify_claim_match(claim, candidates)
    if result.relationship == "same" and result.matched_investigation_id:
        playback = _load_playback(result.matched_investigation_id, convex_client)
        return {
            "kind": "same",
            "investigationId": result.matched_investigation_id,
            "claim": claim,
            "canonicalClaim": canonical,
            "reason": result.reason,
            "playback": playback,
            "matchedClaim": result.candidate_claim,
        }
    if result.relationship == "variant" and result.matched_investigation_id:
        playback = _load_playback(result.matched_investigation_id, convex_client)
        return {
            "kind": "variant",
            "investigationId": result.matched_investigation_id,
            "claim": claim,
            "canonicalClaim": canonical,
            "reason": result.reason,
            "aspect": result.aspect,
            "playback": playback,
            "ancestorClaim": result.candidate_claim,
        }
    return {"kind": "unrelated", "claim": claim, "canonicalClaim": canonical, "reason": result.reason}


def _load_playback(investigation_id: str, convex_client: Any | None) -> dict[str, Any] | None:
    if convex_client is not None:
        try:
            bundle = convex_client.query("investigations:getPlayback", {"investigationId": investigation_id})
            if bundle:
                return bundle.get("playback")
        except Exception:
            pass
    if not investigation_id.isalnum():
        return None
    path = _RUNS_DIR / f"{investigation_id}.json"
    if path.is_file():
        try:
            return json.loads(path.read_text(encoding="utf-8")).get("playback")
        except (OSError, json.JSONDecodeError):
            return None
    return None