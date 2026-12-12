"""Raw Exa response (camelCase JSON) -> ProvenanceRecord list."""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from .models import ProvenanceRecord, sha256_text
from .urls import canonicalize_url, domain_of


def normalize_response(
    raw: Dict[str, Any],
    *,
    endpoint: str,
    query: Optional[str],
    params: Dict[str, Any],
    retrieved_at: str,
    cache_key: str,
) -> List[ProvenanceRecord]:
    statuses = {s.get("id"): s.get("status") for s in (raw.get("statuses") or []) if isinstance(s, dict)}
    records: List[ProvenanceRecord] = []
    for r in raw.get("results") or []:
        url = r.get("url") or r.get("id") or ""
        text = r.get("text")
        content_hash = sha256_text(text) if isinstance(text, str) else None
        canon = canonicalize_url(url)
        rid = sha256_text("%s|%s|%s" % (canon, content_hash or "", retrieved_at))[:20]
        records.append(
            ProvenanceRecord(
                record_id=rid,
                id=r.get("id") or url,
                url=url,
                canonical_url=canon,
                domain=domain_of(url),
                title=r.get("title"),
                author=r.get("author"),
                published_date=r.get("publishedDate"),
                crawl_date=r.get("crawlDate"),
                retrieved_at=retrieved_at,
                endpoint=endpoint,
                query=query,
                search_params=params,
                exa_request_id=raw.get("requestId"),
                text=text if isinstance(text, str) else None,
                highlights=list(r.get("highlights") or []),
                summary=r.get("summary"),
                content_hash=content_hash,
                text_length=len(text) if isinstance(text, str) else 0,
                cost_dollars=raw.get("costDollars"),
                cache_key=cache_key,
                snapshot_at=r.get("snapshotAt"),
                content_status=statuses.get(r.get("id")) or statuses.get(url),
            )
        )
    return records
