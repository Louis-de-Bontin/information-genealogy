"""Stubs for claim → plan → InvestigationPlayback (worker output)."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field

# Import plan type from exa stubs conceptually; duplicate minimal fields to avoid cross-package dep at scaffold
class UserInput(BaseModel):
    raw: str
    kind: str = "claim_text"  # claim_text | article_url | social_post_url


class QueryPlan(BaseModel):
    claim_text: str
    roles: list[str] = Field(default_factory=lambda: ["main", "recent_window", "origin_window"])
    snapshot_as_of: str | None = None
    cache_mode: str = "normal"


def query_plan(user_input: UserInput | str) -> QueryPlan:
    """Turn user claim or URL into Exa query plan for the Data engineer."""
    if isinstance(user_input, str):
        user_input = UserInput(raw=user_input)
    return QueryPlan(claim_text=user_input.raw)


def build_graph(exa_output: dict[str, Any]) -> dict[str, Any]:
    """Map exa_layer_contract export to InvestigationPlayback dict."""
    raise NotImplementedError("Grok extraction + LLM-as-judge; write to data/cache/")