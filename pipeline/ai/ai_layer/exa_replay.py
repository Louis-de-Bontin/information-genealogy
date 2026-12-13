"""Disk cache for live Exa /search and /contents responses (record/replay)."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Any

from ai_layer.paths import REPO_ROOT

DEFAULT_CACHE_DIR = REPO_ROOT / "data" / "cache" / "exa" / "replay"


def cache_dir() -> Path:
    raw = os.environ.get("EXA_CACHE_DIR") or os.environ.get("EXA_LAYER_CACHE_DIR") or ""
    if raw.strip():
        return Path(raw.strip()).expanduser()
    return DEFAULT_CACHE_DIR


def request_cache_key(endpoint: str, body: dict[str, Any]) -> str:
    normalized = json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    digest = hashlib.sha256(f"{endpoint}\n{normalized}".encode("utf-8")).hexdigest()
    return digest


def _path_for_key(key: str) -> Path:
    return cache_dir() / f"{key}.json"


def load_cached(key: str) -> dict[str, Any] | None:
    path = _path_for_key(key)
    if not path.is_file():
        return None
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    raw = payload.get("raw")
    return raw if isinstance(raw, dict) else None


def store_cached(key: str, *, endpoint: str, body: dict[str, Any], raw: dict[str, Any]) -> None:
    directory = cache_dir()
    directory.mkdir(parents=True, exist_ok=True)
    record = {
        "endpoint": endpoint,
        "request_body": body,
        "raw": raw,
    }
    _path_for_key(key).write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")