import { v, type Infer } from "convex/values";

export const timestampValidator = v.number();

export const investigationStatusValidator = v.union(
  v.literal("queued"),
  v.literal("researching"),
  v.literal("ready"),
  v.literal("failed"),
);

export const sourceTypeValidator = v.union(
  v.literal("government"),
  v.literal("research"),
  v.literal("news"),
  v.literal("social"),
  v.literal("other"),
);

export const sourceRoleValidator = v.union(
  v.literal("primary_evidence"),
  v.literal("reports"),
  v.literal("repeats"),
  v.literal("clarifies"),
  v.literal("corrects"),
  v.literal("retracts"),
);

export const dateBasisValidator = v.union(
  v.literal("published"),
  v.literal("updated"),
  v.literal("archived"),
  v.literal("unknown"),
);

export const sourceNodeValidator = v.object({
  id: v.string(),
  url: v.string(),
  title: v.string(),
  publisher: v.string(),
  sourceType: sourceTypeValidator,
  role: sourceRoleValidator,
  at: v.union(timestampValidator, v.null()),
  dateBasis: dateBasisValidator,
  snapshotAt: v.optional(timestampValidator),
  snapshotUrl: v.optional(v.string()),
  excerpt: v.string(),
});

export const relationshipKindValidator = v.union(
  v.literal("cites"),
  v.literal("quotes"),
  v.literal("possible_derivation"),
  v.literal("corrects"),
  v.literal("retracts"),
);

export const sourceRelationshipValidator = v.object({
  id: v.string(),
  fromId: v.string(),
  toId: v.string(),
  kind: relationshipKindValidator,
  evidence: v.object({
    url: v.string(),
    quote: v.optional(v.string()),
    reason: v.string(),
    mutationSummary: v.optional(v.string()),
  }),
});

export const milestoneKindValidator = v.union(
  v.literal("earliest_observed"),
  v.literal("wording_changed"),
  v.literal("spread"),
  v.literal("official_response"),
  v.literal("correction"),
  v.literal("retraction"),
);

export const timelineMilestoneValidator = v.object({
  id: v.string(),
  at: timestampValidator,
  kind: milestoneKindValidator,
  title: v.string(),
  detail: v.string(),
  nodeIds: v.array(v.string()),
  edgeIds: v.array(v.string()),
});

export const xSampleBucketValidator = v.object({
  id: v.string(),
  kind: v.literal("x_sample"),
  startAt: timestampValidator,
  endAt: timestampValidator,
  sampleSize: v.number(),
  counts: v.object({
    repeatsClaim: v.number(),
    questionsClaim: v.number(),
    sharesCorrection: v.number(),
    other: v.number(),
  }),
  method: v.string(),
  exampleUrls: v.array(v.string()),
});

export const pollBucketValidator = v.object({
  id: v.string(),
  kind: v.literal("poll"),
  startAt: timestampValidator,
  endAt: timestampValidator,
  publishedAt: timestampValidator,
  sampleSize: v.union(v.number(), v.null()),
  population: v.string(),
  question: v.string(),
  responses: v.array(
    v.object({
      label: v.string(),
      percent: v.number(),
    }),
  ),
  sourceUrl: v.string(),
});

export const reactionBucketValidator = v.union(xSampleBucketValidator, pollBucketValidator);

export const reactionTrackValidator = v.object({
  status: v.union(v.literal("pending"), v.literal("available"), v.literal("unavailable")),
  buckets: v.array(reactionBucketValidator),
});

export const assessmentValidator = v.union(
  v.literal("supported"),
  v.literal("contradicted"),
  v.literal("mixed"),
  v.literal("unresolved"),
);

export const investigationConclusionValidator = v.object({
  asOf: timestampValidator,
  assessment: assessmentValidator,
  summary: v.string(),
  evidenceNodeIds: v.array(v.string()),
  unresolved: v.array(v.string()),
});

export const investigationPlaybackValidator = v.object({
  investigation: v.object({
    id: v.string(),
    question: v.string(),
    claim: v.union(v.string(), v.null()),
    status: investigationStatusValidator,
    error: v.optional(v.string()),
  }),
  nodes: v.array(sourceNodeValidator),
  edges: v.array(sourceRelationshipValidator),
  milestones: v.array(timelineMilestoneValidator),
  reaction: reactionTrackValidator,
  conclusion: v.union(investigationConclusionValidator, v.null()),
});

/** Convex `playback` field on investigations documents. */
export const playbackFieldValidator = investigationPlaybackValidator;

export type InvestigationPlaybackFromValidator = Infer<typeof investigationPlaybackValidator>;