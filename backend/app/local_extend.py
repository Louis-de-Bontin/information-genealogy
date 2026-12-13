"""Extend a saved local run with a claim variant."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from ai_layer.canonical_claim import canonicalize_claim
from ai_layer.judge_config import resolve_judge
from ai_layer.variant_merge import merge_variant_playback, run_variant_exa_search
from ai_layer.checks import validate_graph

from app.pipeline import RUNS_DIR, PipelineError

_EXTEND_TIMEOUT_S = float(os.environ.get("VARIANT_EXTEND_TIMEOUT_S", "45"))


def _run_variant_merge(
    existing: dict[str, Any],
    *,
    run_id: str,
    raw_input: str,
    new_claim: str,
    ancestor_claim: str,
) -> dict[str, Any]:
    try:
        exa_export = run_variant_exa_search(new_claim)
    except Exception:
        exa_export = None
    return merge_variant_playback(
        existing,
        investigation_id=run_id,
        raw_input=raw_input,
        new_claim=new_claim,
        ancestor_claim=ancestor_claim,
        exa_export=exa_export,
        judge=resolve_judge(),
    )


def extend_local_run(
    run_id: str,
    raw_input: str,
    *,
    ancestor_claim: str,
    new_claim: str,
) -> dict[str, Any]:
    if not run_id.isalnum():
        raise PipelineError("Unknown run.", 404)
    path = RUNS_DIR / f"{run_id}.json"
    if not path.is_file():
        raise PipelineError("Unknown run.", 404)
    saved = json.loads(path.read_text(encoding="utf-8"))
    existing = saved.get("playback") or {}
    focal_input = str(saved.get("input") or (existing.get("investigation") or {}).get("question") or "")

    from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeout

    try:
        with ThreadPoolExecutor(max_workers=1) as pool:
            future = pool.submit(
                _run_variant_merge,
                existing,
                run_id=run_id,
                raw_input=raw_input,
                new_claim=new_claim,
                ancestor_claim=ancestor_claim,
            )
            merged = future.result(timeout=_EXTEND_TIMEOUT_S)
    except FuturesTimeout:
        raise PipelineError(
            f"Variant extension timed out after {int(_EXTEND_TIMEOUT_S)} seconds.",
            504,
        ) from None

    errors = validate_graph(merged)
    if errors:
        raise PipelineError(errors[0], 500)

    mutation = None
    for edge in merged.get("edges") or []:
        mut = (edge.get("evidence") or {}).get("mutationSummary")
        if mut:
            mutation = mut
            break

    updated = {
        **saved,
        "input": focal_input,
        "playback": merged,
        "extensions": [
            *(saved.get("extensions") or []),
            {
                "inputRaw": raw_input,
                "canonicalClaim": canonicalize_claim(new_claim),
                "mutationSummary": mutation,
            },
        ],
    }
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(updated, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, path)
    updated["cached"] = True
    return updated