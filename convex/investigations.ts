import { v } from "convex/values";
import { mutation, query, type MutationCtx } from "./_generated/server";
import {
  investigationConclusionValidator,
  investigationPlaybackValidator,
  sourceNodeValidator,
  sourceRelationshipValidator,
  timelineMilestoneValidator,
  reactionTrackValidator,
} from "../contracts/playback-validators";
import { canonicalizeClaim } from "./lib/canonicalClaim";
import { normalizeInput } from "./lib/normalizeInput";
import { isActiveCacheCandidate } from "./lib/inputCache";
import { normalizeUrl } from "./lib/normalizeUrl";
import { unresolvedPlaybackReferences } from "./lib/playbackRefs";
import type { Id } from "./_generated/dataModel";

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

async function syncNodeUrls(ctx: MutationCtx, investigationId: Id<"investigations">, nodes: { id: string; url: string }[]) {
  const existing = await ctx.db
    .query("nodeUrls")
    .withIndex("by_investigation", (q) => q.eq("investigationId", investigationId))
    .collect();
  for (const row of existing) {
    await ctx.db.delete(row._id);
  }
  for (const node of nodes) {
    const key = normalizeUrl(node.url);
    if (!key || key.startsWith("input://")) continue;
    await ctx.db.insert("nodeUrls", { url: key, investigationId, nodeId: node.id });
  }
}

export const startInvestigation = mutation({
  args: { input: v.string(), forceFresh: v.optional(v.boolean()) },
  returns: v.object({
    investigationId: v.id("investigations"),
    reused: v.boolean(),
  }),
  handler: async (ctx, { input, forceFresh }) => {
    const trimmed = input.trim();
    if (!trimmed) {
      throw new Error("Input cannot be empty");
    }
    const inputKey = normalizeInput(trimmed);
    const now = Date.now();
    if (forceFresh) {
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
    }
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
    const patch: Record<string, unknown> = { playback, revision, lastSeq: args.seq };
    if (args.investigation.status === "ready" && args.investigation.claim) {
      patch.canonicalClaim = canonicalizeClaim(args.investigation.claim);
      patch.displayClaim = args.investigation.claim;
    }
    await ctx.db.patch(args.investigationId, patch);
    if (args.investigation.status === "ready") {
      await syncNodeUrls(ctx, args.investigationId, args.nodes);
    }
    return { accepted: true, revision };
  },
});

export const lookupNodeUrl = query({
  args: { url: v.string() },
  returns: v.union(
    v.object({
      investigationId: v.id("investigations"),
      nodeId: v.string(),
      url: v.string(),
    }),
    v.null(),
  ),
  handler: async (ctx, { url }) => {
    const key = normalizeUrl(url);
    if (!key) return null;
    const hit = await ctx.db.query("nodeUrls").withIndex("by_url", (q) => q.eq("url", key)).first();
    if (!hit) return null;
    return { investigationId: hit.investigationId, nodeId: hit.nodeId, url: hit.url };
  },
});

export const listClaimCandidates = query({
  args: { claim: v.string() },
  returns: v.array(
    v.object({
      investigationId: v.id("investigations"),
      canonicalClaim: v.string(),
      displayClaim: v.string(),
      question: v.string(),
    }),
  ),
  handler: async (ctx, { claim }) => {
    const canonical = canonicalizeClaim(claim);
    if (!canonical) return [];
    const hits = await ctx.db
      .query("investigations")
      .withSearchIndex("search_canonical", (q) => q.search("canonicalClaim", canonical))
      .take(12);
    return hits
      .filter((doc) => doc.playback.investigation.status === "ready" && doc.canonicalClaim)
      .slice(0, 5)
      .map((doc) => ({
        investigationId: doc._id,
        canonicalClaim: doc.canonicalClaim ?? canonical,
        displayClaim: doc.displayClaim ?? doc.playback.investigation.claim ?? canonical,
        question: doc.playback.investigation.question,
      }));
  },
});

export const appendExtension = mutation({
  args: {
    investigationId: v.id("investigations"),
    secret: v.string(),
    inputRaw: v.string(),
    canonicalClaim: v.string(),
    mutationSummary: v.optional(v.string()),
  },
  returns: v.null(),
  handler: async (ctx, args) => {
    const workerSecret = process.env.WORKER_SECRET;
    if (!workerSecret || args.secret !== workerSecret) {
      throw new Error("Unauthorized");
    }
    const doc = await ctx.db.get(args.investigationId);
    if (!doc) return null;
    const extensions = [
      ...(doc.extensions ?? []),
      {
        inputRaw: args.inputRaw,
        canonicalClaim: args.canonicalClaim,
        addedAt: Date.now(),
        mutationSummary: args.mutationSummary,
      },
    ];
    await ctx.db.patch(args.investigationId, { extensions });
    return null;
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