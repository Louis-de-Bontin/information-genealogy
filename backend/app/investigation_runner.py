"""Run live Exa research and publish playback batches to Convex."""

from __future__ import annotations

import logging
import os
import time
from typing import Any

from ai_layer.checks import validate_playback
from ai_layer.exa_client import ExaNotConfigured, resolve_mode
from ai_layer.exa_flow import investigate_with_exa
from ai_layer.publish_batches import build_publish_batch_frames, materialize_frames
from convex import ConvexClient

log = logging.getLogger("backend.investigation")

PUBLISH_GAP_S = 0.8


def _convex() -> ConvexClient:
    url = os.environ.get("CONVEX_URL", "").strip()
    if not url:
        raise RuntimeError("CONVEX_URL is not set")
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


def run_investigation(investigation_id: str, claim_input: str, *, reused: bool) -> dict[str, Any]:
    """Background task: Exa -> batched publishBatch. No-op when Convex reused a cache hit."""
    if reused:
        return {"status": "reused", "investigationId": investigation_id}

    try:
        resolve_mode("live")
    except ValueError:
        pass
    if resolve_mode(None) != "live":
        client = _convex()
        _fail(
            client,
            investigation_id,
            "Live Exa needs EXA_API_KEY. Set the key or use cached cases offline.",
        )
        return {"status": "failed", "error": "missing_exa_key"}

    client = _convex()
    secret = _worker_secret()

    try:
        run = investigate_with_exa(claim_input, mode="live", judge="grok" if (os.environ.get("XAI_API_KEY") or os.environ.get("GROK_API_KEY")) else "offline")
    except ExaNotConfigured as exc:
        _fail(client, investigation_id, str(exc))
        return {"status": "failed", "error": "exa_not_configured"}

    playback = run.result.graph
    inv = playback.setdefault("investigation", {})
    inv["question"] = claim_input
    inv["id"] = investigation_id

    errors = validate_playback(playback)
    if errors:
        _fail(client, investigation_id, errors[0])
        return {"status": "failed", "error": "invalid_playback"}

    partials = build_publish_batch_frames(playback)
    frames = materialize_frames(partials)
    seq = 0
    published = 0
    for frame in frames:
        if _is_cancelled(client, investigation_id):
            log.info("investigation %s cancelled; stopped at seq %s", investigation_id, seq)
            return {"status": "cancelled", "published": published}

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

    return {
        "status": "ready",
        "investigationId": investigation_id,
        "mode": run.mode,
        "nodes": len(playback.get("nodes") or []),
        "published": published,
    }


def _fail(client: ConvexClient, investigation_id: str, message: str) -> None:
    secret = _worker_secret()
    client.mutation(
        "investigations:failInvestigation",
        {
            "investigationId": investigation_id,
            "secret": secret,
            "message": message,
        },
    )