"""Thin Exa client for the AI layer.

Mock is the default when `EXA_API_KEY` is unset. Mock reads
`fixtures/exa_search_d1.json` and does not open a socket.

EXA_MODE:
  mock    — D1 fixture only (no socket).
  offline — replay cache only; a miss raises ExaError.
  replay  — cache hit returns cached JSON; miss calls live once and records (default when a key is set).
  live    — always call Exa; still records into the replay cache.
"""

from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from ai_layer import exa_replay

FIXTURE_PATH = Path(__file__).resolve().parent / "fixtures" / "exa_search_d1.json"
_VALID_MODES = frozenset({"mock", "offline", "replay", "live"})


class ExaError(RuntimeError):
    """Exa client failed before a playback could be built."""


class ExaNotConfigured(ExaError):
    """Live mode was requested without a key or without exa-py."""


class ExaCallBudgetExceeded(ExaError):
    """Per-run Exa call cap exceeded (EXA_MAX_CALLS_PER_RUN)."""


def resolve_mode(mode: str | None = None, *, api_key: str | None = None) -> str:
    """Pick mock, offline, replay, or live."""
    if mode is not None:
        picked = mode.strip().lower()
        if picked not in _VALID_MODES:
            raise ValueError(f"mode must be one of {sorted(_VALID_MODES)}")
        return picked
    env_mode = os.environ.get("EXA_MODE", "").strip().lower()
    if env_mode:
        if env_mode not in _VALID_MODES:
            raise ValueError(f"EXA_MODE must be one of {sorted(_VALID_MODES)}")
        return env_mode
    key = api_key if api_key is not None else os.environ.get("EXA_API_KEY", "")
    if not key.strip():
        return "mock"
    return "replay"


def load_exa_class() -> type:
    """Import Exa from exa-py. Live network modes only."""
    try:
        from exa_py import Exa
    except ImportError as exc:
        raise ExaNotConfigured(
            "Live Exa needs exa-py. Install it with: pip install exa-py. "
            "Leave EXA_API_KEY unset to stay on the mock fixture."
        ) from exc
    return Exa


def _parse_time(value: str | None) -> datetime | None:
    if not value or not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


def _in_window(result: dict[str, Any], start: str | None, end: str | None) -> bool:
    if not start and not end:
        return True
    published = _parse_time(result.get("publishedDate"))
    if published is None:
        return False
    start_at = _parse_time(start)
    end_at = _parse_time(end)
    if start_at is not None and published < start_at:
        return False
    if end_at is not None and published > end_at:
        return False
    return True


def _attr(item: Any, *names: str) -> Any:
    if isinstance(item, dict):
        for name in names:
            if name in item and item[name] is not None:
                return item[name]
        return None
    for name in names:
        if hasattr(item, name):
            value = getattr(item, name)
            if value is not None:
                return value
    return None


def _as_list(value: Any) -> list[Any]:
    if value is None:
        return []
    if isinstance(value, list):
        return value
    return [value]


def normalize_result(item: Any) -> dict[str, Any]:
    """One Exa result in the HTTP shape, whether it came from JSON or exa-py."""
    highlights = [str(part) for part in _as_list(_attr(item, "highlights")) if str(part).strip()]
    scores = _as_list(_attr(item, "highlightScores", "highlight_scores"))
    highlight_scores = []
    for score in scores:
        try:
            highlight_scores.append(float(score))
        except (TypeError, ValueError):
            continue
    published = _attr(item, "publishedDate", "published_date")
    score = _attr(item, "score")
    try:
        score_value = None if score is None else float(score)
    except (TypeError, ValueError):
        score_value = None
    url = _attr(item, "url") or ""
    return {
        "id": _attr(item, "id") or url,
        "url": url,
        "title": _attr(item, "title"),
        "publishedDate": published,
        "author": _attr(item, "author"),
        "score": score_value,
        "text": _attr(item, "text"),
        "highlights": highlights,
        "highlightScores": highlight_scores,
        "summary": _attr(item, "summary"),
    }


def _cost_total(raw: Any) -> float:
    cost = _attr(raw, "costDollars", "cost_dollars")
    if cost is None:
        return 0.0
    total = _attr(cost, "total")
    try:
        return float(total)
    except (TypeError, ValueError):
        return 0.0


def normalize_response(raw: Any, *, search_type: str | None = None) -> dict[str, Any]:
    """Search or contents payload in the HTTP shape."""
    results = [normalize_result(item) for item in _as_list(_attr(raw, "results"))]
    payload: dict[str, Any] = {
        "requestId": str(_attr(raw, "requestId", "request_id") or ""),
        "results": results,
        "searchTime": float(_attr(raw, "searchTime", "search_time") or 0),
        "costDollars": {"total": _cost_total(raw)},
    }
    if search_type is not None:
        resolved = _attr(raw, "resolvedSearchType", "resolved_search_type") or search_type
        payload["resolvedSearchType"] = resolved
    statuses = _attr(raw, "statuses")
    if statuses is not None:
        payload["statuses"] = statuses
    image = None
    for result, source in zip(results, _as_list(_attr(raw, "results"))):
        image = _attr(source, "image")
        if image:
            result["image"] = image
    return payload


def _default_num_results(requested: int) -> int:
    override = os.environ.get("EXA_NUM_RESULTS", "").strip()
    if override.isdigit():
        return max(1, min(25, int(override)))
    return requested


def _highlight_max_chars() -> int:
    override = os.environ.get("EXA_HIGHLIGHT_MAX_CHARS", "").strip()
    if override.isdigit():
        return max(200, min(2000, int(override)))
    return 600


def _contents_max_chars() -> int:
    override = os.environ.get("EXA_TEXT_MAX_CHARACTERS", "").strip()
    if override.isdigit():
        return max(500, min(8000, int(override)))
    return 2500


class ExaClient:
    """Search and contents. Mock reads the D1 fixture. Network modes use record/replay cache."""

    def __init__(
        self,
        *,
        mode: str | None = None,
        api_key: str | None = None,
        fixture_path: Path | None = None,
        sdk_loader: Callable[[], type] | None = None,
        max_calls: int | None = None,
    ) -> None:
        if api_key is None:
            api_key = os.environ.get("EXA_API_KEY", "")
        self.api_key = api_key
        self.mode = resolve_mode(mode, api_key=api_key)
        self.fixture_path = fixture_path or FIXTURE_PATH
        self._sdk_loader = sdk_loader or load_exa_class
        cap = max_calls if max_calls is not None else os.environ.get("EXA_MAX_CALLS_PER_RUN", "10")
        try:
            self._max_calls = max(1, int(cap))
        except (TypeError, ValueError):
            self._max_calls = 10
        self._calls_made = 0
        if self.mode in {"live", "replay", "offline"} and self.mode != "offline" and not self.api_key.strip():
            raise ExaNotConfigured(
                "EXA_API_KEY is required for EXA_MODE=live or replay. "
                "Use EXA_MODE=mock or offline for keyless runs."
            )

    @property
    def calls_made(self) -> int:
        return self._calls_made

    def search(
        self,
        query: str,
        *,
        search_type: str = "auto",
        num_results: int = 10,
        start_published_date: str | None = None,
        end_published_date: str | None = None,
    ) -> dict[str, Any]:
        num_results = _default_num_results(num_results)
        if self.mode == "mock":
            return self._search_mock(
                query,
                search_type=search_type,
                num_results=num_results,
                start_published_date=start_published_date,
                end_published_date=end_published_date,
            )
        body = {
            "query": query,
            "type": search_type,
            "num_results": num_results,
            "start_published_date": start_published_date,
            "end_published_date": end_published_date,
            "contents": {
                "highlights": {
                    "query": query,
                    "max_characters": _highlight_max_chars(),
                },
            },
        }
        return self._cached_call("search", body, lambda: self._search_live_sdk(body))

    def get_contents(self, urls: list[str]) -> dict[str, Any]:
        if self.mode == "mock":
            return self._contents_mock(urls)
        body = {
            "urls": list(urls),
            "text": {"max_characters": _contents_max_chars()},
            "highlights": True,
        }
        return self._cached_call("contents", body, lambda: self._contents_live_sdk(body))

    def _cached_call(
        self,
        endpoint: str,
        body: dict[str, Any],
        live_fn: Callable[[], dict[str, Any]],
    ) -> dict[str, Any]:
        key = exa_replay.request_cache_key(endpoint, body)
        if self.mode in {"offline", "replay"}:
            cached = exa_replay.load_cached(key)
            if cached is not None:
                return normalize_response(
                    cached,
                    search_type=body.get("type") if endpoint == "search" else None,
                )
            if self.mode == "offline":
                raise ExaError(
                    f"Exa offline cache miss for {endpoint}. "
                    f"Run once with EXA_MODE=replay or live to record, or use the mock fixture."
                )
        if self._calls_made >= self._max_calls:
            raise ExaCallBudgetExceeded(
                f"Exa call cap reached ({self._max_calls} per run). Raise EXA_MAX_CALLS_PER_RUN or use EXA_MODE=offline."
            )
        self._calls_made += 1
        raw = live_fn()
        exa_replay.store_cached(key, endpoint=endpoint, body=body, raw=raw)
        return normalize_response(raw, search_type=body.get("type") if endpoint == "search" else None)

    def _load_fixture(self) -> dict[str, Any]:
        return json.loads(self.fixture_path.read_text(encoding="utf-8"))

    def _search_mock(
        self,
        query: str,
        *,
        search_type: str,
        num_results: int,
        start_published_date: str | None,
        end_published_date: str | None,
    ) -> dict[str, Any]:
        fixture = self._load_fixture()
        images = {
            item.get("url"): item.get("image")
            for item in fixture.get("results") or []
            if isinstance(item, dict) and item.get("image")
        }
        matched = []
        for item in fixture.get("results") or []:
            if not isinstance(item, dict) or not _in_window(item, start_published_date, end_published_date):
                continue
            result = normalize_result(item)
            image = images.get(result["url"])
            if image:
                result["image"] = image
            matched.append(result)
        limited = matched[: max(0, num_results)]
        digest = hashlib.sha1(
            f"{query}|{search_type}|{start_published_date}|{end_published_date}|{num_results}".encode()
        ).hexdigest()
        return {
            "requestId": digest[:32],
            "resolvedSearchType": search_type,
            "results": limited,
            "searchTime": 0,
            "costDollars": {"total": 0},
        }

    def _contents_mock(self, urls: list[str]) -> dict[str, Any]:
        by_url = {}
        for item in self._load_fixture().get("results") or []:
            if isinstance(item, dict) and item.get("url"):
                by_url[item["url"]] = normalize_result(item)
        results = []
        statuses = []
        for url in urls:
            hit = by_url.get(url)
            if hit is None:
                statuses.append({"id": url, "status": "error", "error": {"tag": "NOT_FOUND"}})
                continue
            results.append(hit)
            statuses.append({"id": url, "status": "success"})
        return {
            "requestId": hashlib.sha1("|".join(urls).encode()).hexdigest()[:32],
            "results": results,
            "statuses": statuses,
            "searchTime": 0,
            "costDollars": {"total": 0},
        }

    def _search_live_sdk(self, body: dict[str, Any]) -> dict[str, Any]:
        exa_cls = self._sdk_loader()
        exa = exa_cls(api_key=self.api_key)
        kwargs: dict[str, Any] = {
            "type": body.get("type", "auto"),
            "num_results": body.get("num_results", 10),
            "contents": body.get("contents"),
        }
        for key in ("start_published_date", "end_published_date"):
            if body.get(key):
                kwargs[key] = body[key]
        raw = exa.search(body["query"], **kwargs)
        return normalize_response(raw, search_type=str(body.get("type") or "auto"))

    def _contents_live_sdk(self, body: dict[str, Any]) -> dict[str, Any]:
        exa_cls = self._sdk_loader()
        exa = exa_cls(api_key=self.api_key)
        raw = exa.get_contents(
            body["urls"],
            text=body.get("text"),
            highlights=body.get("highlights"),
        )
        return normalize_response(raw)