"""FastAPI: /health and /graph (cached JSON by default)."""

from __future__ import annotations

import json
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

_REPO_ROOT = Path(__file__).resolve().parents[2]
_DEMO_CLAIM = "85% of Facebook videos are watched without sound"


def resolve_cached_graph(repo_root: Path | None = None) -> Path:
    """AI-produced D1 graph when it exists, otherwise the EXAMPLE scaffold."""
    root = repo_root or _REPO_ROOT
    produced = root / "data" / "cache" / "d1-graph.json"
    example = root / "data" / "cache" / "demo-graph.json"
    if produced.is_file():
        return produced
    return example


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
    path = resolve_cached_graph()
    if not path.is_file():
        raise HTTPException(status_code=500, detail="Cached graph file missing")
    return json.loads(path.read_text(encoding="utf-8"))


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/graph")
async def graph(
    claim: str = Query(
        default=_DEMO_CLAIM,
        description="User claim. The cached demo serves the D1 graph for every claim.",
    ),
) -> dict:
    # One cached claim for the pitch (D1). The file is produced by pipeline/ai.
    _ = claim
    return _load_cached_graph()