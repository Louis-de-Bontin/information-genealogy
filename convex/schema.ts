import { defineSchema, defineTable } from "convex/server";
import { v } from "convex/values";
import { playbackFieldValidator } from "../contracts/playback-validators";

const extensionEntry = v.object({
  inputRaw: v.string(),
  canonicalClaim: v.string(),
  addedAt: v.number(),
  mutationSummary: v.optional(v.string()),
});

export default defineSchema({
  investigations: defineTable({
    inputKey: v.string(),
    inputRaw: v.string(),
    cancelled: v.boolean(),
    revision: v.number(),
    lastSeq: v.optional(v.number()),
    playback: playbackFieldValidator,
    canonicalClaim: v.optional(v.string()),
    displayClaim: v.optional(v.string()),
    extensions: v.optional(v.array(extensionEntry)),
  })
    .index("by_inputKey", ["inputKey"])
    .searchIndex("search_canonical", { searchField: "canonicalClaim" }),

  nodeUrls: defineTable({
    url: v.string(),
    investigationId: v.id("investigations"),
    nodeId: v.string(),
  })
    .index("by_url", ["url"])
    .index("by_investigation", ["investigationId"]),
});