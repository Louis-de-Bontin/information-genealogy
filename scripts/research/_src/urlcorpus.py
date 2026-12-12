"""Build URL → normalized searchable text from the repo Exa cache and optional raw q*.json."""
from __future__ import annotations

import glob
import json
import os
import re
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[3]
CACHE_PATH = Path(
    os.environ.get(
        "DEMO_CLAIM_CACHE",
        _REPO_ROOT / "data/cache/exa/demo-claim-cache.json",
    )
)
RAW_GLOB_DIR = _REPO_ROOT / "data/cache/exa/raw"
SUPPLEMENT_PATH = _REPO_ROOT / "data/cache/exa/corpus-supplement.json"
MARIO_INPUT = _REPO_ROOT / "data/cache/inputs/mario-nawfal-2124677596520518112.txt"
MARIO_URL = "https://x.com/MarioNawfal/status/2124677596520518112"

# Legacy name used by build_playback.py imports.
SRC = str(CACHE_PATH.parent)


def norm(s: str) -> str:
    return re.sub(
        r"\s+",
        " ",
        s.replace("\u2019", "'")
        .replace("\u2018", "'")
        .replace("\u201c", '"')
        .replace("\u201d", '"'),
    ).strip()


def strings(o):
    if isinstance(o, str):
        yield o
    elif isinstance(o, dict):
        for v in o.values():
            yield from strings(v)
    elif isinstance(o, list):
        for v in o:
            yield from strings(v)


def _append(by: dict[str, list[str]], url: str | None, chunk: str) -> None:
    if not url or not chunk:
        return
    by.setdefault(url, []).append(chunk)


def _ingest_cache_row(by: dict[str, list[str]], row: dict) -> None:
    url = row.get("url")
    parts: list[str] = []
    if row.get("title"):
        parts.append(row["title"])
    for cs in row.get("claim_sentences") or []:
        parts.append(cs)
    if row.get("mutation"):
        parts.append(row["mutation"])
    for h in row.get("hedges") or []:
        parts.append(h)
    note = row.get("claim_sentences_note")
    if note:
        parts.append(note)
    if parts:
        _append(by, url, " ".join(parts))


def _ingest_raw_exa_json(by: dict[str, list[str]], path: str) -> None:
    d = json.load(open(path, encoding="utf-8"))
    resp = d.get("response", d)
    if not isinstance(resp, dict):
        return
    for res in resp.get("results", []) or []:
        u = res.get("url")
        if not u:
            continue
        by.setdefault(u, []).append(" ".join(strings(res)))


def build() -> dict[str, str]:
    """url -> normalized text from merged cache rows plus optional raw Exa JSON files."""
    by: dict[str, list[str]] = {}

    if CACHE_PATH.is_file():
        cache = json.load(open(CACHE_PATH, encoding="utf-8"))
        for row in cache.get("rows", []):
            _ingest_cache_row(by, row)
        nyt = cache.get("nyt_source") or {}
        nyt_url = nyt.get("url")
        reps = nyt.get("claim_sentences_from_republications") or []
        if nyt_url and reps:
            _append(by, nyt_url, " ".join(reps))
        if nyt.get("headline"):
            _append(by, nyt_url, nyt["headline"])
        if nyt.get("note"):
            _append(by, nyt_url, nyt["note"])

    if RAW_GLOB_DIR.is_dir():
        pattern = str(RAW_GLOB_DIR / "*.json")
        for f in sorted(glob.glob(pattern)):
            _ingest_raw_exa_json(by, f)

    # Full Mario post (x.com is not in Exa corpus).
    if MARIO_INPUT.is_file():
        mario_text = MARIO_INPUT.read_text(encoding="utf-8")
        by.setdefault(MARIO_URL, []).append(mario_text)

    if SUPPLEMENT_PATH.is_file():
        sup = json.load(open(SUPPLEMENT_PATH, encoding="utf-8"))
        for url, extra in sup.items():
            if url.startswith("_"):
                continue
            _append(by, url, extra if isinstance(extra, str) else " ".join(extra))

    return {u: norm(" ".join(v)) for u, v in by.items()}


def find(by: dict[str, str], url_sub: str, needle: str) -> str | None:
    n = norm(needle)
    for u, t in by.items():
        if url_sub in u and n in t:
            return u
    return None