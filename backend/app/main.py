"""FastAPI: /health, playback cache, and investigation worker for Convex."""

from __future__ import annotations

import json
import logging
from pathlib import Path

from fastapi import BackgroundTasks, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

log = logging.getLogger("backend")

_REPO_ROOT = Path(__file__).resolve().parents[2]
_DEFAULT_PLAYBACK = _REPO_ROOT / "data" / "cache" / "demo-playback.json"

app = FastAPI(title="Information Genealogy API", version="0.2.0")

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
        raise HTTPException(status_code=500, detail="demo-playback.json missing")
    return json.loads(_DEFAULT_PLAYBACK.read_text(encoding="utf-8"))


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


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


class RunInvestigationBody(BaseModel):
    investigation_id: str = Field(alias="investigationId")
    input: str
    reused: bool = False

    model_config = {"populate_by_name": True}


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
