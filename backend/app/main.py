"""FastAPI: /health and /graph (cached JSON by default)."""

from __future__ import annotations

import json
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

_REPO_ROOT = Path(__file__).resolve().parents[2]
_DEFAULT_GRAPH = _REPO_ROOT / "data" / "cache" / "example-graph.json"
_DEMO_CLAIM = "85% of Facebook videos are watched without sound"

app = FastAPI(title="Information Genealogy API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_methods=["*"],
    allow_headers=["*"],
)


def _load_cached_graph() -> dict:
    if not _DEFAULT_GRAPH.is_file():
        raise HTTPException(status_code=500, detail="Cached graph file missing")
    return json.loads(_DEFAULT_GRAPH.read_text(encoding="utf-8"))


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/graph")
async def graph(
    claim: str = Query(default=_DEMO_CLAIM, description="User claim; cached demo ignores mismatch for now"),
) -> dict:
    # TODO(ai): map claim to data/cache/<slug>.json when live paths exist
    _ = claim
    return _load_cached_graph()