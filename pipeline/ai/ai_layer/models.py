"""Query plan handed to the Data engineer.

The Data stub already reads `claim_text`, `roles`, `snapshot_as_of`, and
`cache_mode`. `calls` is the ordered Exa work. Extra fields are safe for a
Pydantic model that ignores unknown keys.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

InputKind = Literal["claim_text", "article_url", "social_post_url"]
SearchRole = Literal[
    "seed",
    "main",
    "recent_window",
    "origin_window",
    "synthesis",
    "snapshot_search",
]
CacheMode = Literal["normal", "offline"]
QueryFrom = Literal["claim_text", "seed_claim_core"]


class UserInput(BaseModel):
    raw: str
    kind: InputKind = "claim_text"


class SearchCall(BaseModel):
    """One Exa request. Data maps these fields onto the Exa HTTP body."""

    id: str
    role: SearchRole
    query: str
    search_type: Literal["auto", "deep", "lite"] = "auto"
    num_results: int = Field(ge=1, le=100)
    start_published_date: str | None = None
    end_published_date: str | None = None
    origin_strategy: str | None = Field(
        default=None,
        description=(
            "Set when origin_window has no end date yet. "
            "'first_year_with_3_figure_hits' means: after the main search, "
            "set endPublishedDate to 31 Dec of the first year that has 3 or more "
            "results whose highlights contain the claim's figure."
        ),
    )
    additional_queries: list[str] = Field(default_factory=list)
    with_synthesis: bool = False
    snapshot_as_of: str | None = None
    query_from: QueryFrom = "claim_text"


class QueryPlan(BaseModel):
    schema_version: Literal["0.1"] = "0.1"
    claim_text: str
    raw: str
    input_kind: InputKind
    roles: list[str]
    calls: list[SearchCall]
    highlights_query: str = ""
    snapshot_as_of: str | None = None
    cache_mode: CacheMode = "normal"
    warnings: list[str] = Field(default_factory=list)
