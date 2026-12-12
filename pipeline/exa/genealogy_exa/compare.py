"""Time-based comparison WITHOUT Snapshot.

1. Published-date windows: same query, different start/end_published_date windows.
2. Re-fetch & hash: re-fetch known URLs later (live content) and compare content hashes / diffs.
"""
from __future__ import annotations

import difflib
import json
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple, Union

from .client import DateLike, GenealogyExa, iso_utc
from .models import ProvenanceRecord, sha256_text

# ---------------------------------------------------------------- windows

def make_windows(start: Union[date, str], end: Union[date, str], step_days: int) -> List[Tuple[str, str]]:
    """Split [start, end) into consecutive windows of step_days. Returns ISO strings."""
    s = date.fromisoformat(start) if isinstance(start, str) else start
    e = date.fromisoformat(end) if isinstance(end, str) else end
    out = []
    while s < e:
        nxt = min(s + timedelta(days=step_days), e)
        out.append((iso_utc(s), iso_utc(nxt)))
        s = nxt
    return out


@dataclass
class WindowResult:
    start: str
    end: str
    records: List[ProvenanceRecord]
    cache_hit: bool
    cost_total: Optional[float]


def search_windows(
    client: GenealogyExa, query: str, windows: Iterable[Tuple[DateLike, DateLike]], **search_kwargs: Any
) -> List[WindowResult]:
    """Run the same query once per published-date window (one API call per window; cached)."""
    out = []
    for start, end in windows:
        r = client.search(query, start_published_date=start, end_published_date=end, **search_kwargs)
        total = (r.cost_dollars or {}).get("total") if isinstance(r.cost_dollars, dict) else None
        out.append(WindowResult(iso_utc(start), iso_utc(end), r.records, r.cache_hit, total))
    return out


def build_timeline(records: Iterable[ProvenanceRecord]) -> List[ProvenanceRecord]:
    """Order by published_date (ISO strings sort lexically); records with null dates go last."""
    recs = list(records)
    return sorted(recs, key=lambda r: (r.published_date is None, r.published_date or "", r.canonical_url))


def first_seen_by_url(results: Sequence[WindowResult]) -> Dict[str, Dict[str, Any]]:
    """For each canonical URL, the earliest window it appeared in plus its dates/domain."""
    seen: Dict[str, Dict[str, Any]] = {}
    for w in sorted(results, key=lambda w: w.start):
        for r in w.records:
            seen.setdefault(
                r.canonical_url,
                {"window_start": w.start, "window_end": w.end, "published_date": r.published_date,
                 "domain": r.domain, "title": r.title, "content_hash": r.content_hash},
            )
    return seen

# ----------------------------------------------------- re-fetch & hash diff

@dataclass
class ContentChange:
    url: str
    changed: bool
    first_observation: bool
    old_hash: Optional[str]
    new_hash: Optional[str]
    old_retrieved_at: Optional[str]
    new_retrieved_at: str
    whitespace_only: bool = False
    similarity: Optional[float] = None
    lines_added: int = 0
    lines_removed: int = 0
    diff: str = ""


def _norm(text: Optional[str]) -> str:
    return " ".join((text or "").split())


def diff_records(old: Optional[ProvenanceRecord], new: ProvenanceRecord, max_diff_chars: int = 4000) -> ContentChange:
    if old is None:
        return ContentChange(new.canonical_url, False, True, None, new.content_hash, None, new.retrieved_at)
    changed = old.content_hash != new.content_hash
    ch = ContentChange(new.canonical_url, changed, False, old.content_hash, new.content_hash,
                       old.retrieved_at, new.retrieved_at)
    if changed:
        ch.whitespace_only = _norm(old.text) == _norm(new.text)
        a, b = (old.text or "").splitlines(), (new.text or "").splitlines()
        ch.similarity = round(difflib.SequenceMatcher(None, old.text or "", new.text or "", autojunk=False).ratio(), 4) \
            if len(old.text or "") + len(new.text or "") < 200_000 else None
        lines = list(difflib.unified_diff(a, b, "old@" + old.retrieved_at, "new@" + new.retrieved_at, lineterm="", n=1))
        ch.lines_added = sum(1 for l in lines if l.startswith("+") and not l.startswith("+++"))
        ch.lines_removed = sum(1 for l in lines if l.startswith("-") and not l.startswith("---"))
        ch.diff = "\n".join(lines)[:max_diff_chars]
    return ch


class VersionStore:
    """Append-only history of observations per canonical URL (one JSONL file per URL)."""

    def __init__(self, directory: Union[str, Path]):
        self.dir = Path(directory)
        self.dir.mkdir(parents=True, exist_ok=True)

    def _path(self, canonical_url: str) -> Path:
        return self.dir / (sha256_text(canonical_url)[:24] + ".jsonl")

    def add(self, record: ProvenanceRecord) -> None:
        with self._path(record.canonical_url).open("a", encoding="utf-8") as f:
            f.write(json.dumps(record.model_dump(), ensure_ascii=False) + "\n")

    def history(self, canonical_url: str) -> List[ProvenanceRecord]:
        p = self._path(canonical_url)
        if not p.exists():
            return []
        return [ProvenanceRecord(**json.loads(l)) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]

    def latest(self, canonical_url: str) -> Optional[ProvenanceRecord]:
        h = self.history(canonical_url)
        return h[-1] if h else None


def track_urls(
    client: GenealogyExa,
    store: VersionStore,
    urls: Sequence[str],
    *,
    max_age_hours: Optional[int] = 0,
    text_max_characters: Optional[int] = 10000,
) -> List[ContentChange]:
    """Re-fetch URLs (bypassing the local cache so each call is a new observation), append to the
    version store, and report changes against the previous stored observation.

    Keep text_max_characters identical between observations, otherwise truncation looks like change.
    max_age_hours=0 requests live content from Exa (documented in exa-py get_contents).
    """
    fr = client.get_contents(urls, max_age_hours=max_age_hours, text_max_characters=text_max_characters, refresh=True)
    changes = []
    for rec in fr.records:
        if rec.content_hash is None:
            continue
        prev = store.latest(rec.canonical_url)
        store.add(rec)
        changes.append(diff_records(prev, rec))
    return changes


def track_url(client: GenealogyExa, store: VersionStore, url: str, **kw: Any) -> Optional[ContentChange]:
    res = track_urls(client, store, [url], **kw)
    return res[0] if res else None
