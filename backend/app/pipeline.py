"""Live investigation without Convex: Exa search + Grok judge, saved per input."""

from __future__ import annotations

import hashlib
import json
import logging
import os
import time
from pathlib import Path
from typing import Any

log = logging.getLogger("backend.pipeline")

_REPO_ROOT = Path(__file__).resolve().parents[2]
RUNS_DIR = _REPO_ROOT / "data" / "cache" / "runs"


class PipelineError(RuntimeError):
    def __init__(self, message: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.status_code = status_code


def _has(name: str) -> bool:
    return bool(os.environ.get(name, "").strip())


def pipeline_config() -> dict[str, Any]:
    """What a run will use. Exposed on /health so the UI can show it."""
    from ai_layer.exa_client import resolve_mode
    from ai_layer.judge_config import resolve_judge

    try:
        exa = resolve_mode(None)
    except ValueError:
        exa = "invalid"
    return {
        "exa": exa,
        "judge": resolve_judge(),
    }


def _run_path(text: str, judge: str) -> Path:
    key = hashlib.sha256(f"v2|live|{judge}|{' '.join(text.lower().split())}".encode()).hexdigest()[:20]
    return RUNS_DIR / f"{key}.json"


def run_pipeline(text: str, *, refresh: bool = False) -> dict[str, Any]:
    """Return {playback, mode, judge, cached, warnings, stats} for one claim or URL."""
    from ai_layer.checks import validate_graph
    from ai_layer.exa_client import ExaError
    from ai_layer.exa_flow import InvestigationInputError, investigate_with_exa

    if not text:
        raise PipelineError("Enter a claim or a URL.")
    from ai_layer.exa_client import resolve_mode

    exa_mode = resolve_mode(None)
    if exa_mode == "mock":
        raise PipelineError(
            "EXA_API_KEY is not set. Use EXA_MODE=offline with a recorded cache, or set EXA_API_KEY for replay/live.",
            503,
        )

    judge = pipeline_config()["judge"]
    path = _run_path(text, judge)
    if not refresh and path.is_file():
        saved = json.loads(path.read_text(encoding="utf-8"))
        saved.setdefault("id", path.stem)
        saved.setdefault("input", text)
        saved.setdefault("savedAt", int(path.stat().st_mtime * 1000))
        saved["cached"] = True
        return saved

    started = time.monotonic()
    try:
        run = investigate_with_exa(text, mode=exa_mode, judge=judge)
    except InvestigationInputError as exc:
        raise PipelineError(str(exc), 422) from exc
    except ExaError as exc:
        raise PipelineError(f"Exa failed: {exc}", 502) from exc
    except Exception as exc:  # noqa: BLE001 - surface SDK/network failures to the UI
        log.exception("pipeline run failed")
        raise PipelineError(f"Pipeline failed: {exc.__class__.__name__}: {exc}", 502) from exc

    playback = run.result.graph
    errors = validate_graph(playback)
    if errors:
        raise PipelineError(f"Pipeline produced invalid playback: {errors[0]}", 500)
    if not playback.get("nodes"):
        raise PipelineError("Exa found no pages that state this claim. Try different wording.", 404)

    export = run.export
    result = {
        "id": path.stem,
        "input": text,
        "savedAt": int(time.time() * 1000),
        "playback": playback,
        "mode": run.mode,
        "judge": run.result.judge,
        "cached": False,
        "warnings": [*(export.get("warnings") or []), *run.result.warnings],
        "stats": {
            "searches": len(export.get("searches") or []),
            "mentions": len(export.get("mentions") or []),
            "nodes": len(playback.get("nodes") or []),
            "edges": len(playback.get("edges") or []),
            "costDollars": (export.get("budget") or {}).get("cost_dollars_original"),
            "seconds": round(time.monotonic() - started, 1),
        },
    }
    RUNS_DIR.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return result


def list_runs() -> list[dict[str, Any]]:
    """Saved live runs, newest first, without their playback bodies."""
    if not RUNS_DIR.is_dir():
        return []
    runs = []
    for path in RUNS_DIR.glob("*.json"):
        try:
            saved = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        playback = saved.get("playback") or {}
        runs.append(
            {
                "id": path.stem,
                "input": saved.get("input") or (playback.get("investigation") or {}).get("question") or path.stem,
                "savedAt": saved.get("savedAt") or int(path.stat().st_mtime * 1000),
                "judge": saved.get("judge"),
                "nodes": len(playback.get("nodes") or []),
            }
        )
    runs.sort(key=lambda run: run["savedAt"], reverse=True)
    return runs


def load_run(run_id: str) -> dict[str, Any]:
    if not run_id.isalnum():
        raise PipelineError("Unknown run.", 404)
    path = RUNS_DIR / f"{run_id}.json"
    if not path.is_file():
        raise PipelineError("Unknown run.", 404)
    saved = json.loads(path.read_text(encoding="utf-8"))
    saved.setdefault("id", run_id)
    saved.setdefault("savedAt", int(path.stat().st_mtime * 1000))
    saved["cached"] = True
    return saved
