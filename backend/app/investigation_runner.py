"""Run live Exa research and publish playback batches to Convex."""

from __future__ import annotations

import logging
import os
import time
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeout
from typing import Any

from ai_layer.checks import validate_playback
from ai_layer.exa_client import ExaError, ExaNotConfigured, resolve_mode
from ai_layer.exa_flow import investigate_with_exa
from ai_layer.judge_config import resolve_judge
from ai_layer.playback import skeleton_playback_from_export
from ai_layer.publish_batches import build_publish_batch_frames, materialize_frames
from convex import ConvexClient

from app.convex_reachability import is_convex_reachable

log = logging.getLogger("backend.investigation")

PUBLISH_GAP_S = 0.8
RUN_TIMEOUT_S = float(os.environ.get("INVESTIGATION_TIMEOUT_S", "90"))
VARIANT_EXTEND_TIMEOUT_S = float(os.environ.get("VARIANT_EXTEND_TIMEOUT_S", "45"))


def _validate_worker_env() -> None:
    if not os.environ.get("CONVEX_URL", "").strip():
        raise RuntimeError("CONVEX_URL is not set")
    if not os.environ.get("WORKER_SECRET", "").strip():
        raise RuntimeError("WORKER_SECRET is not set")


def _convex() -> ConvexClient:
    url = os.environ.get("CONVEX_URL", "").strip()
    if not url:
        raise RuntimeError("CONVEX_URL is not set")
    if not is_convex_reachable(url, timeout_s=1.0):
        raise RuntimeError("Convex deployment is unreachable")
    return ConvexClient(url)


def _worker_secret() -> str:
    secret = os.environ.get("WORKER_SECRET", "").strip()
    if not secret:
        raise RuntimeError("WORKER_SECRET is not set")
    return secret


def _is_cancelled(client: ConvexClient, investigation_id: str) -> bool:
    meta = client.query("investigations:getInvestigationMeta", {"investigationId": investigation_id})
    if meta is None:
        return True
    return bool(meta.get("cancelled"))


def _fail(client: ConvexClient | None, investigation_id: str, message: str) -> None:
    readable = (message or "Investigation failed.")[:500]
    if client is None:
        log.error("investigation %s failed (no Convex client): %s", investigation_id, readable)
        return
    try:
        _fail_mutation(client, investigation_id, readable)
    except Exception:
        log.exception("investigation %s failed and could not reach Convex: %s", investigation_id, readable)


def _fail_mutation(client: ConvexClient, investigation_id: str, message: str) -> None:
    secret = _worker_secret()
    client.mutation(
        "investigations:failInvestigation",
        {
            "investigationId": investigation_id,
            "secret": secret,
            "message": message,
        },
    )


def _publish_frames(
    client: ConvexClient,
    investigation_id: str,
    claim_input: str,
    playback: dict[str, Any],
    *,
    start_seq: int = 0,
) -> tuple[int, int]:
    secret = _worker_secret()
    inv = playback.setdefault("investigation", {})
    inv["id"] = investigation_id
    inv["question"] = claim_input
    partials = build_publish_batch_frames(playback)
    frames = materialize_frames(partials)
    seq = start_seq
    published = 0
    for frame in frames:
        if _is_cancelled(client, investigation_id):
            break
        inv_patch = frame.get("investigation") or inv
        payload = {
            "investigationId": investigation_id,
            "secret": secret,
            "seq": seq,
            "investigation": {
                **inv_patch,
                "id": investigation_id,
                "question": claim_input,
            },
            "nodes": frame.get("nodes") or [],
            "edges": frame.get("edges") or [],
            "milestones": frame.get("milestones") or [],
            "reaction": frame.get("reaction") or {"status": "pending", "buckets": []},
            "conclusion": frame.get("conclusion"),
        }
        result = client.mutation("investigations:publishBatch", payload)
        if result.get("accepted"):
            published += 1
        seq += 1
        time.sleep(PUBLISH_GAP_S)
    return published, seq


def run_investigation(investigation_id: str, claim_input: str, *, reused: bool) -> dict[str, Any]:
    """Background task: Exa -> batched publishBatch. No-op when Convex reused a cache hit."""
    if reused:
        return {"status": "reused", "investigationId": investigation_id}

    client: ConvexClient | None = None
    early_seq = 0

    try:
        _validate_worker_env()
        client = _convex()
    except Exception as exc:
        log.error("worker env invalid: %s", exc)
        try:
            client = _convex()
            _fail(client, investigation_id, str(exc))
        except Exception:
            _fail(None, investigation_id, str(exc))
        return {"status": "failed", "error": "worker_env"}

    mode = resolve_mode(None)
    if mode == "mock":
        _fail(
            client,
            investigation_id,
            "Worker needs real Exa (EXA_MODE=replay or live with EXA_API_KEY). Mock is for fixtures only.",
        )
        return {"status": "failed", "error": "mock_mode"}

    def after_exa(export: dict[str, Any]) -> None:
        nonlocal early_seq
        skeleton = skeleton_playback_from_export(
            export,
            investigation_id=investigation_id,
            question=claim_input,
        )
        _, early_seq = _publish_frames(client, investigation_id, claim_input, skeleton, start_seq=0)

    def _work() -> Any:
        judge = resolve_judge(None)
        return investigate_with_exa(
            claim_input,
            mode=mode,
            judge=judge,
            on_after_exa=after_exa,
        )

    try:
        with ThreadPoolExecutor(max_workers=1) as pool:
            future = pool.submit(_work)
            run = future.result(timeout=RUN_TIMEOUT_S)
    except FuturesTimeout:
        _fail(client, investigation_id, f"Investigation timed out after {int(RUN_TIMEOUT_S)} seconds.")
        return {"status": "failed", "error": "timeout"}
    except ExaNotConfigured as exc:
        _fail(client, investigation_id, str(exc))
        return {"status": "failed", "error": "exa_not_configured"}
    except ExaError as exc:
        _fail(client, investigation_id, str(exc))
        return {"status": "failed", "error": "exa_error"}
    except Exception as exc:  # noqa: BLE001
        log.exception("investigation %s failed", investigation_id)
        _fail(client, investigation_id, f"{exc.__class__.__name__}: {exc}")
        return {"status": "failed", "error": exc.__class__.__name__}

    playback = run.result.graph
    inv = playback.setdefault("investigation", {})
    inv["question"] = claim_input
    inv["id"] = investigation_id

    errors = validate_playback(playback)
    if errors:
        _fail(client, investigation_id, errors[0])
        return {"status": "failed", "error": "invalid_playback"}

    published, _ = _publish_frames(
        client,
        investigation_id,
        claim_input,
        playback,
        start_seq=early_seq,
    )

    return {
        "status": "ready",
        "investigationId": investigation_id,
        "mode": run.mode,
        "nodes": len(playback.get("nodes") or []),
        "published": published,
    }


def run_variant_extension(
    investigation_id: str,
    raw_input: str,
    *,
    ancestor_claim: str,
    new_claim: str,
) -> dict[str, Any]:
    """Attach a variant to an existing Convex investigation and publish merged playback."""
    from ai_layer.canonical_claim import canonicalize_claim
    from ai_layer.exa_client import ExaError, ExaNotConfigured, resolve_mode
    from ai_layer.variant_merge import merge_variant_playback, run_variant_exa_search

    _validate_worker_env()
    client = _convex()

    def _work() -> dict[str, Any]:
        bundle = client.query("investigations:getPlayback", {"investigationId": investigation_id})
        if not bundle:
            raise RuntimeError("not_found")
        existing = bundle["playback"]
        focal_question = str((existing.get("investigation") or {}).get("question") or ancestor_claim)
        mode = resolve_mode(None)
        exa_export = None
        if mode != "mock":
            try:
                exa_export = run_variant_exa_search(new_claim)
            except (ExaNotConfigured, ExaError) as exc:
                log.warning("variant Exa search skipped: %s", exc)
        judge = resolve_judge(None)
        merged = merge_variant_playback(
            existing,
            investigation_id=investigation_id,
            raw_input=raw_input,
            new_claim=new_claim,
            ancestor_claim=ancestor_claim,
            exa_export=exa_export,
            judge=judge,
        )
        mutation = None
        for edge in merged.get("edges") or []:
            mut = (edge.get("evidence") or {}).get("mutationSummary")
            if mut:
                mutation = mut
                break
        secret = _worker_secret()
        client.mutation(
            "investigations:appendExtension",
            {
                "investigationId": investigation_id,
                "secret": secret,
                "inputRaw": raw_input,
                "canonicalClaim": canonicalize_claim(new_claim),
                "mutationSummary": mutation,
            },
        )
        errors = validate_playback(merged)
        if errors:
            raise RuntimeError(errors[0])
        published, _ = _publish_frames(client, investigation_id, focal_question, merged, start_seq=0)
        return {"status": "ready", "investigationId": investigation_id, "published": published, "variant": True}

    try:
        with ThreadPoolExecutor(max_workers=1) as pool:
            return pool.submit(_work).result(timeout=VARIANT_EXTEND_TIMEOUT_S)
    except FuturesTimeout:
        _fail(client, investigation_id, f"Variant extension timed out after {int(VARIANT_EXTEND_TIMEOUT_S)} seconds.")
        return {"status": "failed", "error": "timeout"}
    except RuntimeError as exc:
        if str(exc) == "not_found":
            _fail(client, investigation_id, "Investigation not found for variant extension.")
            return {"status": "failed", "error": "not_found"}
        _fail(client, investigation_id, str(exc))
        return {"status": "failed", "error": "invalid_playback"}
    except Exception as exc:  # noqa: BLE001
        log.exception("variant extension failed for %s", investigation_id)
        _fail(client, investigation_id, f"{exc.__class__.__name__}: {exc}")
        return {"status": "failed", "error": exc.__class__.__name__}