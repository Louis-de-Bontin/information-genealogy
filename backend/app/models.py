"""Retired graph-contract placeholders. Live JSON is InvestigationPlayback (contracts/playback-contract.ts)."""

from __future__ import annotations

from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field


class GraphMode(str, Enum):
    live = "live"
    cached = "cached"


class NodeKind(str, Enum):
    doc = "doc"
    claim = "claim"


class Stance(str, Enum):
    repeats_as_fact = "repeats_as_fact"
    questions_or_debunks = "questions_or_debunks"
    reports_original = "reports_original"
    unclear = "unclear"


class Independence(str, Enum):
    independent = "independent"
    repetition = "repetition"
    unknown = "unknown"


class EdgeType(str, Enum):
    derived_from = "derived-from"
    similar_to = "similar-to"
    mutated_to = "mutated-to"


class MutationDiff(BaseModel):
    before: str
    after: str


class GraphNode(BaseModel):
    id: str
    kind: NodeKind
    url: str | None = None
    source: str | None = None
    title: str | None = None
    published_at: str | None = None
    snapshot_as_of: str | None = None  # retired graph-contract; unused (D14)
    text: str
    excerpt: str | None = None
    stance: Stance | None = None
    cluster_id: str | None = None
    is_origin: bool
    independence: Independence


class GraphEdge(BaseModel):
    id: str
    source: str
    target: str
    type: EdgeType
    confidence: float = Field(ge=0.0, le=1.0)
    evidence: str | None = None
    diff: MutationDiff | None = None


class KeyMutation(BaseModel):
    edge_id: str
    description: str


class GraphSummary(BaseModel):
    origin_node_id: str | None
    independent_count: int = Field(ge=0)
    repetition_count: int = Field(ge=0)
    key_mutations: list[KeyMutation]


class ProvenanceGraph(BaseModel):
    schema_version: Literal["0.1"] = "0.1"
    claim: str
    generated_at: str
    mode: GraphMode
    is_example: bool | None = None
    nodes: list[GraphNode]
    edges: list[GraphEdge]
    summary: GraphSummary