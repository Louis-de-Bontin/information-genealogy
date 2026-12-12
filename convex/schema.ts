import { defineSchema, defineTable } from "convex/server";
import { v } from "convex/values";
import { playbackFieldValidator } from "../contracts/playback-validators";

export default defineSchema({
  investigations: defineTable({
    inputKey: v.string(),
    inputRaw: v.string(),
    cancelled: v.boolean(),
    revision: v.number(),
    lastSeq: v.optional(v.number()),
    playback: playbackFieldValidator,
  }).index("by_inputKey", ["inputKey"]),
});