"""Extend a saved local run with a claim variant."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from ai_layer.canonical_claim import canonicalize_claim
from ai_layer.judge_config import resolve_judge
from ai_layer.variant_merge import merge_variant_playback, run_variant_exa_search
from ai_layer.checks import validate_graph

from app.pipeline import RUNS_DIR, PipelineError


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
    try:
        exa_export = run_variant_exa_search(new_claim)
    except Exception:
        exa_export = None
    merged = merge_variant_playback(
        existing,
        investigation_id=run_id,
        raw_input=raw_input,
        new_claim=new_claim,
        ancestor_claim=ancestor_claim,
        exa_export=exa_export,
        judge=resolve_judge(),
    )
    errors = validate_graph(merged)
    if errors:
        raise PipelineError(errors[0], 500)
    saved.update(
        {
            "input": raw_input,
            "playback": merged,
            "extensions": [
                *(saved.get("extensions") or []),
                {
                    "inputRaw": raw_input,
                    "canonicalClaim": canonicalize_claim(new_claim),
                    "mutationSummary": (merged.get("edges") or [{}])[-1].get("evidence", {}).get("mutationSummary"),
                },
            ],
        }
    )
    path.write_text(json.dumps(saved, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    saved["cached"] = True
    return saved