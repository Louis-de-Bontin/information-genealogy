"""Normalized provenance record: the contract with the Claim Engine."""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

SCHEMA_VERSION = "1.0"


class ProvenanceRecord(BaseModel):
    """One observation of one web page, as returned by Exa, plus provenance."""

    model_config = ConfigDict(extra="forbid")

    schema_version: str = Field(default=SCHEMA_VERSION, description="Version of this contract.")
    record_id: str = Field(description="Unique per observation: sha256(canonical_url|content_hash|retrieved_at)[:20].")
    id: str = Field(description="Exa's result id (currently the URL). Not guaranteed stable across requests.")
    url: str = Field(description="URL exactly as returned by Exa.")
    canonical_url: str = Field(description="Lowercased host, no www/fragment/tracking params/trailing slash. Use for joining observations of one page.")
    domain: str = Field(description="Canonical domain: lowercased host without 'www.' and port.")
    title: Optional[str] = None
    author: Optional[str] = None
    published_date: Optional[str] = Field(default=None, description="Exa's published date exactly as returned (estimate parsed from the page; often null or date-only).")
    crawl_date: Optional[str] = Field(default=None, description="Exa's crawlDate as returned, if present.")
    retrieved_at: str = Field(description="UTC ISO-8601 time the Exa API call was actually made (preserved on cache replay).")
    endpoint: Literal["search", "contents"]
    query: Optional[str] = Field(default=None, description="Search query; null for /contents.")
    search_params: Dict[str, Any] = Field(default_factory=dict, description="Exact SDK keyword arguments used for the request (snake_case).")
    exa_request_id: Optional[str] = Field(default=None, description="Exa 'requestId' for the whole request.")
    text: Optional[str] = None
    highlights: List[str] = Field(default_factory=list)
    summary: Optional[str] = None
    content_hash: Optional[str] = Field(default=None, description="sha256 hex of text (UTF-8); null when no text was returned.")
    text_length: int = 0
    cost_dollars: Optional[Dict[str, Any]] = Field(default=None, description="Request-level costDollars exactly as returned; identical on every record of the same request. Null if not returned.")
    cache_key: str = Field(description="Key of the cached raw response this record came from.")
    snapshot_at: Optional[str] = Field(default=None, description="Crawl instant of the stored version served for a Snapshot request; null otherwise.")
    content_status: Optional[str] = Field(default=None, description="/contents per-URL status ('success' or 'error'), if reported.")


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def canonical_json(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)
