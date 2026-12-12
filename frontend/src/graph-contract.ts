/**
 * TypeScript mirrors for contracts/graph-contract.json v0.1.
 * Keep in sync when the contract changes.
 */

export type GraphMode = "live" | "cached";

export type NodeKind = "doc" | "claim";

export type Stance =
  | "repeats_as_fact"
  | "questions_or_debunks"
  | "reports_original"
  | "unclear"
  | null;

export type Independence = "independent" | "repetition" | "unknown";

export type EdgeType = "derived-from" | "similar-to" | "mutated-to";

export interface MutationDiff {
  before: string;
  after: string;
}

export interface GraphNode {
  id: string;
  kind: NodeKind;
  url: string | null;
  source: string | null;
  title: string | null;
  published_at: string | null;
  snapshot_as_of: string | null;
  text: string;
  excerpt: string | null;
  stance: Stance;
  cluster_id: string | null;
  is_origin: boolean;
  independence: Independence;
}

export interface GraphEdge {
  id: string;
  source: string;
  target: string;
  type: EdgeType;
  confidence: number;
  evidence: string | null;
  diff: MutationDiff | null;
}

export interface KeyMutation {
  edge_id: string;
  description: string;
}

export interface GraphSummary {
  origin_node_id: string | null;
  independent_count: number;
  repetition_count: number;
  key_mutations: KeyMutation[];
}

export interface ProvenanceGraph {
  schema_version: "0.1";
  claim: string;
  generated_at: string;
  mode: GraphMode;
  is_example?: boolean;
  nodes: GraphNode[];
  edges: GraphEdge[];
  summary: GraphSummary;
}