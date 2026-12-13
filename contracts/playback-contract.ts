/**
 * Result of getPlayback({ investigationId }) for a bounded investigation.
 * Publish usable partial results while the run is researching. IDs must stay
 * stable across updates, and every ID referenced in a response must exist in it.
 */
export interface InvestigationPlayback {
  investigation: {
    id: string;
    question: string;
    claim: string | null;
    status: "queued" | "researching" | "ready" | "failed";
    error?: string;
  };
  nodes: SourceNode[];
  edges: SourceRelationship[];
  milestones: TimelineMilestone[];
  reaction: ReactionTrack;
  conclusion: InvestigationConclusion | null;
}

/** All dates are Unix milliseconds in UTC. */
export type Timestamp = number;

/** An appearance of the claim or a documented update, including URL versions. */
export interface SourceNode {
  id: string;
  /** Canonical source URL shared by archived versions. */
  url: string;
  title: string;
  publisher: string;
  sourceType: "government" | "research" | "news" | "social" | "other";
  role:
    | "primary_evidence"
    | "reports"
    | "repeats"
    | "clarifies"
    | "corrects"
    | "retracts";
  /** Historical timeline date. Null places this node in the undated list. */
  at: Timestamp | null;
  /** Archived means the source was observed by this date. */
  dateBasis: "published" | "updated" | "archived" | "unknown";
  /** When the excerpt was read from an archive or republication (not Exa Snapshot API; D14). */
  snapshotAt?: Timestamp;
  /** URL of the page where the excerpt or quote was retrieved (often a republication). */
  snapshotUrl?: string;
  excerpt: string;
}

export interface SourceRelationship {
  id: string;
  /** The source doing the citing, quoting, correcting, or retracting. */
  fromId: string;
  /** The source it refers to. */
  toId: string;
  kind: "cites" | "quotes" | "possible_derivation" | "corrects" | "retracts";
  evidence: {
    url: string;
    quote?: string;
    reason: string;
    /** Short note when a variant changed a figure or scope (e.g. "10% -> 15%"). */
    mutationSummary?: string;
  };
}

/** Editorial moments worth interrupting autoplay for. */
export interface TimelineMilestone {
  id: string;
  at: Timestamp;
  kind:
    | "earliest_observed"
    | "wording_changed"
    | "spread"
    | "official_response"
    | "correction"
    | "retraction";
  title: string;
  detail: string;
  nodeIds: string[];
  edgeIds: string[];
}

export interface ReactionTrack {
  status: "pending" | "available" | "unavailable";
  buckets: ReactionBucket[];
}

/** Show an X bucket after endAt, and a poll after its results are published. */
export type ReactionBucket =
  | {
      id: string;
      kind: "x_sample";
      startAt: Timestamp;
      endAt: Timestamp;
      sampleSize: number;
      /** Mutually exclusive counts from the retrieved, deduplicated posts. */
      counts: {
        repeatsClaim: number;
        questionsClaim: number;
        sharesCorrection: number;
        other: number;
      };
      method: string;
      exampleUrls: string[];
    }
  | {
      id: string;
      kind: "poll";
      startAt: Timestamp;
      endAt: Timestamp;
      /** Date the poll results became public. */
      publishedAt: Timestamp;
      sampleSize: number | null;
      population: string;
      question: string;
      responses: { label: string; percent: number }[];
      sourceUrl: string;
    };

export interface InvestigationConclusion {
  asOf: Timestamp;
  assessment: "supported" | "contradicted" | "mixed" | "unresolved";
  summary: string;
  /** Links the assessment to the primary evidence and documented revisions. */
  evidenceNodeIds: string[];
  unresolved: string[];
}