"""Fast Convex reachability probe so matchers skip a dead deployment."""

from __future__ import annotations

import logging
import time
from typing import Any

from app.deadline import DeadlineExceeded, run_with_deadline

log = logging.getLogger("backend.convex")

_CACHE: dict[str, tuple[float, bool]] = {}
_CACHE_TTL_S = 30.0
_PROBE_TIMEOUT_S = 1.0
_CLIENT_TIMEOUT_S = 2.0


def _probe(url: str) -> bool:
    def _ping() -> bool:
        from convex import ConvexClient

        client = ConvexClient(url)
        client.query("investigations:lookupNodeUrl", {"url": "https://reachability.invalid/__probe"})
        return True

    try:
        run_with_deadline(_ping, _PROBE_TIMEOUT_S)
        return True
    except Exception as exc:
        log.debug("Convex unreachable at %s: %s", url, exc)
        return False


def is_convex_reachable(url: str) -> bool:
    key = url.strip()
    if not key:
        return False
    now = time.monotonic()
    cached = _CACHE.get(key)
    if cached and now - cached[0] < _CACHE_TTL_S:
        return cached[1]
    ok = _probe(key)
    _CACHE[key] = (now, ok)
    return ok


def mark_convex_unreachable(url: str) -> None:
    key = url.strip()
    if key:
        _CACHE[key] = (time.monotonic(), False)


def open_convex_client(url: str) -> Any:
    """Construct ConvexClient under a short deadline."""

    def _make() -> Any:
        from convex import ConvexClient

        return ConvexClient(url)

    try:
        return run_with_deadline(_make, _CLIENT_TIMEOUT_S)
    except DeadlineExceeded as exc:
        mark_convex_unreachable(url)
        raise exc