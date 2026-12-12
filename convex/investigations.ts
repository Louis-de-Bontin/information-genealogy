import { v } from "convex/values";
import { mutation, query } from "./_generated/server";
import {
  investigationConclusionValidator,
  investigationPlaybackValidator,
  sourceNodeValidator,
  sourceRelationshipValidator,
  timelineMilestoneValidator,
  reactionTrackValidator,
} from "../contracts/playback-validators";
import { INPUT_CACHE_MS, normalizeInput } from "./lib/normalizeInput";
import { unresolvedPlaybackReferences } from "./lib/playbackRefs";

function emptyPlayback(id: string, question: string) {
  return {
    investigation: {
      id,
      question,
      claim: null as string | null,
      status: "queued" as const,
    },
    nodes: [],
    edges: [],
    milestones: [],
    reaction: { status: "pending" as const, buckets: [] },
    conclusion: null,
  };
}

function isActiveCacheCandidate(
  doc: { cancelled: boolean; playback: { investigation: { status: string } }; _creationTime: number },
  now: number,
) {
  if (doc.cancelled) return false;
  const status = doc.playback.investigation.status;
  if (status !== "queued" && status !== "researching" && status !== "ready") return false;
  return now - doc._creationTime < INPUT_CACHE_MS;
}

export const startInvestigation = mutation({
  args: { input: v.string() },
  returns: v.object({
    investigationId: v.id("investigations"),
    reused: v.boolean(),
  }),
  handler: async (ctx, { input }) => {
    const trimmed = input.trim();
    if (!trimmed) {
      throw new Error("Input cannot be empty");
    }
    const inputKey = normalizeInput(trimmed);
    const now = Date.now();
    const recent = await ctx.db
      .query("investigations")
      .withIndex("by_inputKey", (q) => q.eq("inputKey", inputKey))
      .order("desc")
      .take(20);
    for (const doc of recent) {
      if (isActiveCacheCandidate(doc, now)) {
        return { investigationId: doc._id, reused: true };
      }
    }
    const investigationId = await ctx.db.insert("investigations", {
      inputKey,
      inputRaw: trimmed,
      cancelled: false,
      revision: 0,
      playback: emptyPlayback("pending", trimmed),
    });
    await ctx.db.patch(investigationId, {
      playback: emptyPlayback(investigationId, trimmed),
    });
    return { investigationId, reused: false };
  },
});

export const cancelInvestigation = mutation({
  args: { investigationId: v.id("investigations") },
  returns: v.null(),
  handler: async (ctx, { investigationId }) => {
    const doc = await ctx.db.get(investigationId);
    if (!doc) return null;
    await ctx.db.patch(investigationId, { cancelled: true });
    return null;
  },
});

export const getPlayback = query({
  args: { investigationId: v.id("investigations") },
  returns: v.union(
    v.object({
      playback: investigationPlaybackValidator,
      revision: v.number(),
    }),
    v.null(),
  ),
  handler: async (ctx, { investigationId }) => {
    const doc = await ctx.db.get(investigationId);
    if (!doc) return null;
    return { playback: doc.playback, revision: doc.revision };
  },
});

export const getInvestigationMeta = query({
  args: { investigationId: v.id("investigations") },
  returns: v.union(
    v.object({
      cancelled: v.boolean(),
      revision: v.number(),
      lastSeq: v.union(v.number(), v.null()),
    }),
    v.null(),
  ),
  handler: async (ctx, { investigationId }) => {
    const doc = await ctx.db.get(investigationId);
    if (!doc) return null;
    return {
      cancelled: doc.cancelled,
      revision: doc.revision,
      lastSeq: doc.lastSeq ?? null,
    };
  },
});

export const publishBatch = mutation({
  args: {
    investigationId: v.id("investigations"),
    secret: v.string(),
    seq: v.number(),
    investigation: v.object({
      id: v.string(),
      question: v.string(),
      claim: v.union(v.string(), v.null()),
      status: v.union(
        v.literal("queued"),
        v.literal("researching"),
        v.literal("ready"),
        v.literal("failed"),
      ),
      error: v.optional(v.string()),
    }),
    nodes: v.array(sourceNodeValidator),
    edges: v.array(sourceRelationshipValidator),
    milestones: v.array(timelineMilestoneValidator),
    reaction: reactionTrackValidator,
    conclusion: v.union(investigationConclusionValidator, v.null()),
  },
  returns: v.object({ accepted: v.boolean(), revision: v.number() }),
  handler: async (ctx, args) => {
    const workerSecret = process.env.WORKER_SECRET;
    if (!workerSecret || args.secret !== workerSecret) {
      throw new Error("Unauthorized");
    }
    const doc = await ctx.db.get(args.investigationId);
    if (!doc) {
      throw new Error("Investigation not found");
    }
    if (doc.cancelled) {
      return { accepted: false, revision: doc.revision };
    }
    if (doc.lastSeq !== undefined && args.seq <= doc.lastSeq) {
      return { accepted: false, revision: doc.revision };
    }

    const playback = {
      investigation: {
        ...args.investigation,
        id: args.investigationId,
      },
      nodes: args.nodes,
      edges: args.edges,
      milestones: args.milestones,
      reaction: args.reaction,
      conclusion: args.conclusion,
    };

    const refErrors = unresolvedPlaybackReferences(playback);
    if (refErrors.length > 0) {
      throw new Error(refErrors[0]);
    }

    const revision = doc.revision + 1;
    await ctx.db.patch(args.investigationId, {
      playback,
      revision,
      lastSeq: args.seq,
    });
    return { accepted: true, revision };
  },
});

export const failInvestigation = mutation({
  args: {
    investigationId: v.id("investigations"),
    secret: v.string(),
    message: v.string(),
  },
  returns: v.null(),
  handler: async (ctx, { investigationId, secret, message }) => {
    const workerSecret = process.env.WORKER_SECRET;
    if (!workerSecret || secret !== workerSecret) {
      throw new Error("Unauthorized");
    }
    const doc = await ctx.db.get(investigationId);
    if (!doc || doc.cancelled) return null;
    await ctx.db.patch(investigationId, {
      playback: {
        ...doc.playback,
        investigation: {
          ...doc.playback.investigation,
          status: "failed",
          error: message,
        },
      },
      revision: doc.revision + 1,
    });
    return null;
  },
});