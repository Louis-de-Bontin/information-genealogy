"""Canonical URL keys for deduplication (node index and URL match)."""

from __future__ import annotations

import re
from urllib.parse import parse_qs, urlparse, urlunparse

_TRACKING_PARAMS = frozenset(
    {
        "utm_source",
        "utm_medium",
        "utm_campaign",
        "utm_term",
        "utm_content",
        "fbclid",
        "gclid",
        "mc_cid",
        "mc_eid",
    }
)

_HOST_ALIASES = {
    "twitter.com": "x.com",
    "www.twitter.com": "x.com",
    "mobile.twitter.com": "x.com",
}


def normalize_url(url: str) -> str:
    """Lowercase host, drop tracking query params, trim trailing slash on path."""
    raw = url.strip()
    if not raw:
        return ""
    parsed = urlparse(raw if "://" in raw else f"https://{raw}")
    host = (parsed.hostname or "").lower().removeprefix("www.")
    host = _HOST_ALIASES.get(host, host)
    path = parsed.path or "/"
    if path != "/" and path.endswith("/"):
        path = path.rstrip("/")
    query = parse_qs(parsed.query, keep_blank_values=False)
    kept = []
    for key in sorted(query):
        if key.lower() in _TRACKING_PARAMS:
            continue
        for value in query[key]:
            kept.append(f"{key}={value}")
    query_string = "&".join(kept)
    # Match keys ignore http vs https so duplicate nodes are not missed.
    return urlunparse(("https", host, path, "", query_string, ""))


def looks_like_url(text: str) -> bool:
    t = text.strip()
    if re.match(r"^https?://", t, re.I):
        return True
    if re.match(r"^[a-z0-9-]+\.[a-z]{2,}(/|\?|$)", t, re.I):
        return True
    return False