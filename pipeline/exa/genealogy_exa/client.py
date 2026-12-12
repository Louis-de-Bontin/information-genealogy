"""Thin cached wrapper around exa-py."""
from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Union

from .cache import CacheMiss, FileCache, cache_key
from .models import ProvenanceRecord
from .normalize import normalize_response

DateLike = Union[str, date, datetime]


def iso_utc(d: DateLike) -> str:
    """Format a date/datetime/str as the ISO-8601 UTC string Exa documents (e.g. 2023-01-01T00:00:00.000Z)."""
    if isinstance(d, str):
        return d
    if isinstance(d, datetime):
        d = d.astimezone(timezone.utc) if d.tzinfo else d.replace(tzinfo=timezone.utc)
        return d.strftime("%Y-%m-%dT%H:%M:%S.000Z")
    return d.strftime("%Y-%m-%dT00:00:00.000Z")


def _now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


@dataclass
class FetchResult:
    records: List[ProvenanceRecord]
    raw: Dict[str, Any]
    cache_key: str
    cache_hit: bool
    retrieved_at: str
    request_id: Optional[str]
    cost_dollars: Optional[Dict[str, Any]]
    request_body: Optional[Dict[str, Any]] = None


class GenealogyExa:
    """Search / get_contents with local file cache and provenance normalization.

    offline=True never touches the network: a cache miss raises CacheMiss.
    refresh=True on a call bypasses the cache read (and overwrites the entry).
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        cache_dir: Union[str, Path] = "cache",
        offline: bool = False,
        exa: Any = None,
        now: Callable[[], str] = _now_iso,
    ):
        self.cache = FileCache(cache_dir)
        self.offline = offline
        self._exa = exa
        self._api_key = api_key
        self._now = now

    # -- exa-py plumbing ---------------------------------------------------
    @property
    def exa(self):
        if self._exa is None:
            if self.offline:
                raise CacheMiss("offline mode: no network client")
            from exa_py import Exa

            key = self._api_key or os.environ.get("EXA_API_KEY")
            if not key:
                raise RuntimeError("EXA_API_KEY is not set")
            self._exa = Exa(api_key=key)
        return self._exa

    def _call_exa(self, endpoint: str, params: Dict[str, Any]):
        """Invoke the SDK, capturing the raw JSON response and the request body it built."""
        exa = self.exa
        captured: Dict[str, Any] = {}
        original = exa.request
        had_instance_attr = "request" in getattr(exa, "__dict__", {})

        def capture(path, data=None, *a, **k):
            raw = original(path, data, *a, **k)
            captured["raw"] = raw
            captured["body"] = data
            return raw

        exa.request = capture
        try:
            kwargs = dict(params)
            if endpoint == "search":
                exa.search(kwargs.pop("query"), **kwargs)
            else:
                exa.get_contents(kwargs.pop("urls"), **kwargs)
        finally:
            if had_instance_attr:
                exa.request = original
            else:
                del exa.request  # fall back to the class method
        if "raw" not in captured or not isinstance(captured["raw"], dict):
            raise RuntimeError("Exa SDK did not return a JSON object")
        return captured["raw"], captured.get("body")

    def _execute(self, endpoint: str, params: Dict[str, Any], query: Optional[str], refresh: bool) -> FetchResult:
        key = cache_key(endpoint, params)
        entry = None if refresh else self.cache.get(key)
        hit = entry is not None
        if entry is None:
            if self.offline:
                raise CacheMiss("offline mode and no cached response for %s %s" % (endpoint, key))
            raw, body = self._call_exa(endpoint, params)
            entry = {"endpoint": endpoint, "params": params, "request_body": body, "fetched_at": self._now(), "raw": raw}
        raw = entry["raw"]
        records = normalize_response(
            raw, endpoint=endpoint, query=query, params=params, retrieved_at=entry["fetched_at"], cache_key=key
        )
        if not hit:
            self.cache.put(key, entry, [r.model_dump() for r in records])
        return FetchResult(
            records=records, raw=raw, cache_key=key, cache_hit=hit, retrieved_at=entry["fetched_at"],
            request_id=raw.get("requestId"), cost_dollars=raw.get("costDollars"), request_body=entry.get("request_body"),
        )

    # -- public API --------------------------------------------------------
    def search(
        self,
        query: str,
        *,
        num_results: int = 5,
        include_domains: Optional[Sequence[str]] = None,
        exclude_domains: Optional[Sequence[str]] = None,
        start_published_date: Optional[DateLike] = None,
        end_published_date: Optional[DateLike] = None,
        category: Optional[str] = None,
        type: Optional[str] = None,
        text: bool = True,
        text_max_characters: Optional[int] = 10000,
        highlights: bool = True,
        refresh: bool = False,
        extra: Optional[Dict[str, Any]] = None,
    ) -> FetchResult:
        """Search with contents. category/type are passed through to exa-py (see exa_py.api.Category / SearchType)."""
        contents: Dict[str, Any] = {}
        if text:
            contents["text"] = {"max_characters": text_max_characters} if text_max_characters else True
        if highlights:
            contents["highlights"] = True
        params: Dict[str, Any] = {
            "query": query,
            "num_results": num_results,
            "include_domains": list(include_domains) if include_domains else None,
            "exclude_domains": list(exclude_domains) if exclude_domains else None,
            "start_published_date": iso_utc(start_published_date) if start_published_date else None,
            "end_published_date": iso_utc(end_published_date) if end_published_date else None,
            "category": category,
            "type": type,
            "contents": contents if contents else False,
        }
        if extra:
            params.update(extra)
        params = {k: v for k, v in params.items() if v is not None}
        return self._execute("search", params, query, refresh)

    def get_contents(
        self,
        urls: Union[str, Sequence[str]],
        *,
        text: bool = True,
        text_max_characters: Optional[int] = 10000,
        highlights: bool = False,
        max_age_hours: Optional[int] = None,
        refresh: bool = False,
        extra: Optional[Dict[str, Any]] = None,
    ) -> FetchResult:
        """Contents for known URLs. max_age_hours=0 asks Exa for live content (see exa-py docs); -1 = cache only."""
        url_list = [urls] if isinstance(urls, str) else list(urls)
        params: Dict[str, Any] = {
            "urls": url_list,
            "text": ({"max_characters": text_max_characters} if text_max_characters else True) if text else None,
            "highlights": True if highlights else None,
            "max_age_hours": max_age_hours,
        }
        if extra:
            params.update(extra)
        params = {k: v for k, v in params.items() if v is not None}
        return self._execute("contents", params, None, refresh)
