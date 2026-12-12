"""Typed stubs for Data engineer implementation. Matches contracts/exa_layer_contract.json."""

from __future__ import annotations

from typing import Any, Protocol

from pydantic import BaseModel, Field


class QueryPlan(BaseModel):
    """Agreed by hour 1 between AI layer and Data engineer."""

    claim_text: str
    roles: list[str] = Field(
        default_factory=lambda: ["main", "recent_window", "origin_window"],
        description="Search roles: main, recent_window, origin_window, synthesis, snapshot_search",
    )
    snapshot_as_of: str | None = None  # unused in v1; Exa Snapshot API out of scope (D14)
    cache_mode: str = "normal"  # normal | offline


class ExaLayerOutput(BaseModel):
    """Full export shape; implement gather_mentions to populate."""

    schema_version: str = "0.1"
    generated_at: str
    input: dict[str, Any]
    searches: list[dict[str, Any]]
    snapshot: dict[str, Any]
    mentions: list[dict[str, Any]]
    origin_candidate: dict[str, Any] | None
    timeline: dict[str, Any]
    budget: dict[str, Any]
    warnings: list[str]
    provenance: dict[str, Any]
    seed_page: dict[str, Any] | None = None


def gather_mentions(plan: QueryPlan | str, *, cache_mode: str = "normal") -> ExaLayerOutput:
    """Run Exa queries per plan. Data engineer owns implementation."""
    from exa_layer.adapter import build_output  # lazy import: adapter imports this module

    return build_output(plan, cache_mode=cache_mode)


def fetch(plan: QueryPlan) -> ExaLayerOutput:
    """Alias entry point for orchestration."""
    return gather_mentions(plan, cache_mode=plan.cache_mode)


class ExaFetcher(Protocol):
    def __call__(self, plan: QueryPlan) -> ExaLayerOutput: ...