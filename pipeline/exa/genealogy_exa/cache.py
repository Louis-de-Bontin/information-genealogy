"""File cache keyed by sha256(endpoint + params). Raw response + normalized records kept side by side."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from .models import canonical_json
import hashlib


class CacheMiss(RuntimeError):
    """Raised in offline mode when a request has no cached response."""


def cache_key(endpoint: str, params: Dict[str, Any]) -> str:
    return hashlib.sha256(canonical_json({"endpoint": endpoint, "params": params}).encode("utf-8")).hexdigest()


class FileCache:
    def __init__(self, directory: str | Path):
        self.dir = Path(directory)
        self.dir.mkdir(parents=True, exist_ok=True)

    def raw_path(self, key: str) -> Path:
        return self.dir / (key + ".raw.json")

    def records_path(self, key: str) -> Path:
        return self.dir / (key + ".records.json")

    def get(self, key: str) -> Optional[Dict[str, Any]]:
        p = self.raw_path(key)
        if not p.exists():
            return None
        return json.loads(p.read_text(encoding="utf-8"))

    def put(self, key: str, entry: Dict[str, Any], records: List[Dict[str, Any]]) -> None:
        """entry: {endpoint, params, request_body, fetched_at, raw}."""
        self.raw_path(key).write_text(json.dumps(entry, indent=2, ensure_ascii=False), encoding="utf-8")
        self.records_path(key).write_text(json.dumps(records, indent=2, ensure_ascii=False), encoding="utf-8")

    def keys(self) -> List[str]:
        return sorted(p.name[: -len(".raw.json")] for p in self.dir.glob("*.raw.json"))
