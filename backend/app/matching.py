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
    match_classify_timeout_s,
    matching_enabled,
    prefilter_candidates,
)
from ai_layer.url_normalize import looks_like_url, normalize_url

from app.convex_reachability import is_convex_reachable, mark_convex_unreachable, open_convex_client
from app.deadline import DeadlineExceeded, run_with_deadline

log = logging.getLogger("backend.match")

_REPO_ROOT = Path(__file__).resolve().parents[2]
_RUNS_DIR = _REPO_ROOT / "data" / "cache" / "runs"


def match_budget_s() -> float:
    raw = os.environ.get("MATCH_TIMEOUT_S", "12").strip()
    try:
        return max(2.0, min(30.0, float(raw)))
    except ValueError:
        return 12.0


def match_ceiling_s() -> float:
    return match_budget_s() + 1.0


MatchKind = Literal["fresh", "url_hit", "same", "variant", "unrelated", "skipped"]


def warm_match_imports() -> None:
    """Best-effort import warmup so the first user request stays inside the match ceiling."""

    for module in ("convex", "openai"):
        try:
            run_with_deadline(lambda mod=module: __import__(mod), 3.0)
        except Exception:
            log.debug("match import warmup skipped for %s", module)


def _resolve_convex_client(convex_url: str | None, time_left: Any) -> Any | None:
    url = (convex_url or "").strip()
    if not url or time_left() < 0.35:
        return None
    probe_budget = min(1.0, time_left())
    if not is_convex_reachable(url, timeout_s=probe_budget):
        return None
    open_budget = min(2.0, time_left())
    if open_budget < 0.2:
        return None
    try:
        return open_convex_client(url, timeout_s=open_budget)
    except DeadlineExceeded:
        return None
    except Exception as exc:
        log.warning("Convex client creation failed: %s", exc)
        mark_convex_unreachable(url)
        return None


def run_match_endpoint(raw_input: str, convex_url: str | None) -> dict[str, Any]:
    """HTTP handler entry: hard ceiling on total wall time including probe and client construction."""
    ceiling = match_ceiling_s()
    deadline = time.monotonic() + ceiling

    def time_left() -> float:
        return deadline - time.monotonic()

    def _work() -> dict[str, Any]:
        if time_left() <= 0:
            return {"kind": "fresh", "reason": "match timeout"}
        client = _resolve_convex_client(convex_url, time_left)
        return match_input(raw_input, convex_client=client, deadline_at=deadline)

    try:
        return run_with_deadline(_work, max(0.05, time_left()))
    except DeadlineExceeded:
        log.warning("match endpoint exceeded %.1fs ceiling", ceiling)
        return {"kind": "fresh", "reason": "match timeout"}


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


def _local_playback_file(investigation_id: str) -> dict[str, Any] | None:
    if not investigation_id.isalnum():
        return None
    path = _RUNS_DIR / f"{investigation_id}.json"
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8")).get("playback")
    except (OSError, json.JSONDecodeError):
        return None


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


def _convex_query(
    convex_client: Any,
    fn: str,
    args: dict[str, Any],
    *,
    timeout_s: float,
) -> Any | None:
    if timeout_s <= 0:
        return None
    try:
        return run_with_deadline(lambda: convex_client.query(fn, args), timeout_s)
    except DeadlineExceeded:
        log.warning("Convex query %s timed out after %.1fs", fn, timeout_s)
        return None
    except Exception as exc:
        log.warning("Convex query %s failed: %s", fn, exc)
        return None


def _classify_with_deadline(
    claim: str,
    candidates: list[ClaimCandidate],
    *,
    timeout_s: float,
) -> ClaimMatchResult:
    if timeout_s <= 0:
        return ClaimMatchResult("unrelated", "Match timeout; starting a fresh trace.", "none", None, None, None)
    try:
        return run_with_deadline(
            lambda: classify_claim_match(
                claim,
                candidates,
                grok_timeout_s=min(match_classify_timeout_s(), timeout_s),
            ),
            timeout_s,
        )
    except DeadlineExceeded:
        log.warning("claim classify timed out after %.1fs", timeout_s)
        return ClaimMatchResult("unrelated", "Match timeout; starting a fresh trace.", "none", None, None, None)
    except Exception as exc:
        log.warning("claim classify failed: %s", exc)
        return ClaimMatchResult("unrelated", "Matcher unavailable; starting a fresh trace.", "none", None, None, None)


def match_input(
    raw_input: str,
    *,
    convex_client: Any | None = None,
    deadline_at: float | None = None,
) -> dict[str, Any]:
    """Return a match envelope. Never raises; honors the shared deadline_at wall clock."""
    if deadline_at is None:
        deadline_at = time.monotonic() + match_budget_s()
    trimmed = raw_input.strip()
    if not trimmed or not matching_enabled():
        return {"kind": "skipped", "reason": "matching disabled"}

    def time_left() -> float:
        return deadline_at - time.monotonic()

    if time_left() <= 0:
        return {"kind": "fresh", "reason": "match timeout"}

    if looks_like_url(trimmed) and time_left() > 0:
        key = normalize_url(trimmed)
        hit: dict[str, Any] | None = None
        if convex_client is not None and time_left() > 0.2:
            hit = _convex_query(
                convex_client,
                "investigations:lookupNodeUrl",
                {"url": key},
                timeout_s=min(time_left(), 2.0),
            )
        if hit is None and time_left() > 0:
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
    if convex_client is not None and time_left() > 0.2:
        rows = _convex_query(
            convex_client,
            "investigations:listClaimCandidates",
            {"claim": claim},
            timeout_s=min(time_left(), 3.0),
        )
        for row in rows or []:
            pool.append(
                {
                    "investigationId": row["investigationId"],
                    "canonicalClaim": row.get("canonicalClaim") or canonical,
                    "displayClaim": row.get("displayClaim") or claim,
                }
            )
    if not pool and time_left() > 0:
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

    result: ClaimMatchResult = _classify_with_deadline(claim, candidates, timeout_s=time_left())
    if time_left() <= 0:
        if result.relationship in {"same", "variant"} and result.matched_investigation_id:
            return {
                "kind": result.relationship,
                "investigationId": result.matched_investigation_id,
                "claim": claim,
                "canonicalClaim": canonical,
                "reason": result.reason,
                "ancestorClaim": result.candidate_claim if result.relationship == "variant" else None,
                "aspect": result.aspect if result.relationship == "variant" else None,
                "matchedClaim": result.candidate_claim if result.relationship == "same" else None,
            }
        return {"kind": "fresh", "reason": "match timeout"}

    if result.relationship == "same" and result.matched_investigation_id:
        playback = _load_playback(result.matched_investigation_id, convex_client, time_left())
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
        playback = _load_playback(result.matched_investigation_id, convex_client, time_left())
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


def _load_playback(
    investigation_id: str,
    convex_client: Any | None,
    timeout_s: float,
) -> dict[str, Any] | None:
    local = _local_playback_file(investigation_id)
    if local is not None:
        return local
    if convex_client is not None and timeout_s > 0.25:
        bundle = _convex_query(
            convex_client,
            "investigations:getPlayback",
            {"investigationId": investigation_id},
            timeout_s=min(timeout_s, 2.0),
        )
        if bundle:
            return bundle.get("playback")
    return None