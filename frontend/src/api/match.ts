import { requestJson } from "./http";

export type MatchResult = {
  kind: "fresh" | "url_hit" | "same" | "variant" | "unrelated" | "skipped";
  reason?: string;
  investigationId?: string;
  nodeId?: string;
  url?: string;
  claim?: string;
  canonicalClaim?: string;
  matchedClaim?: string;
  ancestorClaim?: string;
  aspect?: string;
  playback?: unknown;
};

export function matchInvestigation(input: string, options: { signal?: AbortSignal } = {}) {
  return requestJson<MatchResult>("/investigations/match", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ input }),
    signal: options.signal,
  });
}

export function extendInvestigation(args: {
  investigationId: string;
  input: string;
  ancestorClaim: string;
  newClaim: string;
}) {
  return requestJson<{ status: string; investigationId: string }>("/investigations/extend", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      investigationId: args.investigationId,
      input: args.input,
      ancestorClaim: args.ancestorClaim,
      newClaim: args.newClaim,
    }),
  });
}

export function extendLocalRun(args: {
  investigationId: string;
  input: string;
  ancestorClaim: string;
  newClaim: string;
}) {
  return requestJson<{ playback: unknown }>("/investigate/extend", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      investigationId: args.investigationId,
      input: args.input,
      ancestorClaim: args.ancestorClaim,
      newClaim: args.newClaim,
    }),
  });
}