"""FastAPI: /health, playback cache, and investigation worker for Convex."""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path

from fastapi import BackgroundTasks, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

log = logging.getLogger("backend")

_REPO_ROOT = Path(__file__).resolve().parents[2]


def _load_env_file(path: Path) -> None:
    """Load KEY=VALUE lines from the repo .env without overriding the shell."""
    if not path.is_file():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip().removeprefix("export ").strip()
        value = value.strip().strip('"').strip("'")
        if key and value and key not in os.environ:
            os.environ[key] = value


_load_env_file(_REPO_ROOT / ".env")
_load_env_file(_REPO_ROOT / ".env.local")
_DEFAULT_PLAYBACK = _REPO_ROOT / "data" / "cache" / "demo-claim-playback.real.json"

app = FastAPI(title="Information Genealogy API", version="0.2.0")


@app.on_event("startup")
def _startup_warm_match() -> None:
    import threading

    from app.matching import warm_match_imports

    threading.Thread(target=warm_match_imports, daemon=True).start()

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_methods=["*"],
    allow_headers=["*"],
)


def _load_demo_playback() -> dict:
    if not _DEFAULT_PLAYBACK.is_file():
        raise HTTPException(status_code=500, detail=f"{_DEFAULT_PLAYBACK.name} missing")
    return json.loads(_DEFAULT_PLAYBACK.read_text(encoding="utf-8"))


@app.get("/health")
async def health() -> dict:
    from app.pipeline import pipeline_config

    return {"status": "ok", **pipeline_config()}


@app.get("/playback")
async def playback(
    investigation_id: str | None = Query(default=None, alias="investigationId"),
) -> dict:
    _ = investigation_id
    return _load_demo_playback()


@app.get("/graph")
async def graph_legacy() -> dict:
    """Legacy route: returns InvestigationPlayback-shaped JSON."""
    return _load_demo_playback()


class InvestigateBody(BaseModel):
    input: str = Field(min_length=1, max_length=2000)
    refresh: bool = False


class ExtendBody(BaseModel):
    investigation_id: str = Field(alias="investigationId", min_length=1)
    input: str = Field(min_length=1, max_length=2000)
    ancestor_claim: str = Field(alias="ancestorClaim", min_length=1)
    new_claim: str = Field(alias="newClaim", min_length=1)

    model_config = {"populate_by_name": True}


@app.post("/investigate/extend")
def investigate_extend(body: ExtendBody) -> dict:
    from app.local_extend import extend_local_run
    from app.pipeline import PipelineError

    try:
        return extend_local_run(
            body.investigation_id,
            body.input.strip(),
            ancestor_claim=body.ancestor_claim,
            new_claim=body.new_claim,
        )
    except PipelineError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc


@app.post("/investigate")
def investigate(body: InvestigateBody) -> dict:
    """Run the live pipeline: Exa search -> Grok judge -> InvestigationPlayback.

    Sync on purpose: FastAPI runs it in a worker thread, so a 30-60 s run does
    not block /health. Finished runs are saved under data/cache/runs/ and
    reused for the same input unless `refresh` is true.
    """
    from app.pipeline import PipelineError, run_pipeline

    try:
        return run_pipeline(body.input.strip(), refresh=body.refresh)
    except PipelineError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc


@app.get("/runs")
def runs() -> list[dict]:
    """Saved live runs (data/cache/runs), newest first."""
    from app.pipeline import list_runs

    return list_runs()


@app.get("/runs/{run_id}")
def run_detail(run_id: str) -> dict:
    from app.pipeline import PipelineError, load_run

    try:
        return load_run(run_id)
    except PipelineError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc


class RunInvestigationBody(BaseModel):
    investigation_id: str = Field(alias="investigationId")
    input: str
    reused: bool = False

    model_config = {"populate_by_name": True}


class MatchBody(BaseModel):
    input: str = Field(min_length=1, max_length=2000)


@app.post("/investigations/match")
def investigations_match(body: MatchBody) -> dict:
    from app.matching import run_match_endpoint

    convex_url = os.environ.get("CONVEX_URL", "").strip() or None
    return run_match_endpoint(body.input.strip(), convex_url)


@app.post("/investigations/extend")
async def investigations_extend(body: ExtendBody, background: BackgroundTasks) -> dict[str, str]:
    from app.investigation_runner import run_variant_extension

    background.add_task(
        run_variant_extension,
        body.investigation_id,
        body.input.strip(),
        ancestor_claim=body.ancestor_claim,
        new_claim=body.new_claim,
    )
    return {"status": "started", "investigationId": body.investigation_id}


@app.post("/investigations/run")
async def investigations_run(body: RunInvestigationBody, background: BackgroundTasks) -> dict[str, str]:
    """Kick off live Exa research and batched Convex publish (localhost worker)."""
    from app.investigation_runner import run_investigation

    background.add_task(
        run_investigation,
        body.investigation_id,
        body.input,
        reused=body.reused,
    )
    return {"status": "started", "investigationId": body.investigation_id}
