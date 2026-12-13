"""Pure-Python Convex HTTP access (no Rust ConvexClient on the request path)."""

from __future__ import annotations

import json
import logging
import urllib.error
import urllib.request
from typing import Any

log = logging.getLogger("backend.convex_http")


class ConvexHttpError(Exception):
    """Convex HTTP call failed or returned an error status."""


def normalize_convex_base(url: str) -> str:
    return url.strip().rstrip("/")


def _post_json(url: str, payload: dict[str, Any], *, timeout_s: float) -> dict[str, Any]:
    body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout_s) as resp:
        raw = resp.read().decode("utf-8")
    return json.loads(raw)


def probe_convex_http(base_url: str, *, timeout_s: float) -> bool:
    """Return True when the deployment answers HTTP quickly (does not use ConvexClient)."""
    base = normalize_convex_base(base_url)
    if timeout_s <= 0:
        return False
    # GET /version when available; fall back to a cheap POST that fails fast on a closed port.
    try:
        req = urllib.request.Request(f"{base}/version", method="GET")
        urllib.request.urlopen(req, timeout=timeout_s)
        return True
    except urllib.error.HTTPError as exc:
        if exc.code < 500:
            return True
    except (urllib.error.URLError, TimeoutError, OSError):
        pass
    try:
        _post_json(
            f"{base}/api/query",
            {
                "path": "investigations:lookupNodeUrl",
                "format": "json",
                "args": {"url": "https://probe.invalid/__reachability"},
            },
            timeout_s=timeout_s,
        )
        return True
    except urllib.error.HTTPError as exc:
        if exc.code < 500:
            return True
    except ConvexHttpError:
        return True
    except (urllib.error.URLError, TimeoutError, OSError):
        return False
    return False


def convex_query(
    base_url: str,
    path: str,
    args: dict[str, Any] | None,
    *,
    timeout_s: float,
) -> Any:
    base = normalize_convex_base(base_url)
    encoded_args: Any = args or {}
    try:
        from convex.values import convex_to_json, json_to_convex

        payload = {
            "path": path,
            "format": "convex_encoded_json",
            "args": convex_to_json(encoded_args),
        }
        response = _post_json(f"{base}/api/query", payload, timeout_s=timeout_s)
        if response.get("status") == "success":
            return json_to_convex(response.get("value"))
        if response.get("status") == "error":
            raise ConvexHttpError(str(response.get("errorMessage") or response))
        raise ConvexHttpError(f"Unexpected Convex response: {response!r}")
    except ImportError:
        payload = {"path": path, "format": "json", "args": encoded_args}
        response = _post_json(f"{base}/api/query", payload, timeout_s=timeout_s)
        if response.get("status") == "success":
            return response.get("value")
        if response.get("status") == "error":
            raise ConvexHttpError(str(response.get("errorMessage") or response))
        raise ConvexHttpError(f"Unexpected Convex response: {response!r}")


class ConvexHttpBridge:
    """Drop-in for matcher code that only needs `.query(path, args)`."""

    def __init__(self, base_url: str) -> None:
        self.base_url = normalize_convex_base(base_url)

    def query(self, path: str, args: dict[str, Any] | None = None, *, timeout_s: float = 2.0) -> Any:
        return convex_query(self.base_url, path, args, timeout_s=timeout_s)