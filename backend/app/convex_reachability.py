"""Convex reachability via HTTP only (never import ConvexClient on the request path)."""

from __future__ import annotations

import logging
import time

from app.convex_http import ConvexHttpBridge, normalize_convex_base, probe_convex_http

log = logging.getLogger("backend.convex")

_CACHE: dict[str, tuple[float, bool]] = {}
_CACHE_TTL_S = 30.0
_DEFAULT_PROBE_TIMEOUT_S = 1.0


def is_convex_reachable(url: str, *, timeout_s: float | None = None) -> bool:
    key = normalize_convex_base(url)
    if not key:
        return False
    now = time.monotonic()
    cached = _CACHE.get(key)
    if cached and now - cached[0] < _CACHE_TTL_S:
        return cached[1]
    probe_budget = _DEFAULT_PROBE_TIMEOUT_S if timeout_s is None else max(0.2, min(_DEFAULT_PROBE_TIMEOUT_S, timeout_s))
    ok = probe_convex_http(key, timeout_s=probe_budget)
    _CACHE[key] = (now, ok)
    if not ok:
        log.debug("Convex HTTP probe failed for %s", key)
    return ok


def mark_convex_unreachable(url: str) -> None:
    key = normalize_convex_base(url)
    if key:
        _CACHE[key] = (time.monotonic(), False)


def open_convex_http_bridge(url: str) -> ConvexHttpBridge:
    """Return an HTTP query bridge after a successful reachability probe."""
    key = normalize_convex_base(url)
    if not key:
        raise ValueError("empty Convex URL")
    if not is_convex_reachable(key):
        mark_convex_unreachable(key)
        raise ConnectionError(f"Convex unreachable at {key}")
    return ConvexHttpBridge(key)