import type { InvestigationPlayback } from "../types/playback";
import { requestJson } from "./http";

export interface PipelineRun {
  id: string;
  input: string;
  savedAt: number;
  playback: InvestigationPlayback;
  /** Exa mode. The backend only runs live. */
  mode: "live";
  /** Grok when XAI_API_KEY is set, else the rule-based judge. */
  judge: "grok" | "offline";
  /** True when the backend served a saved run instead of calling Exa again. */
  cached: boolean;
  warnings: string[];
  stats?: {
    searches: number;
    mentions: number;
    nodes: number;
    edges: number;
    costDollars: number | null;
    seconds: number;
  };
}

export interface SavedRunSummary {
  id: string;
  input: string;
  savedAt: number;
  judge: string | null;
  nodes: number;
}

export interface ApiHealth {
  status: string;
  exa: "mock" | "offline" | "replay" | "live" | "missing_key" | "invalid";
  judge: "grok" | "offline";
}

export function getHealth() {
  return requestJson<ApiHealth>("/health");
}

/** Run Exa search + the AI layer (`pipeline/ai`) for a claim or URL via FastAPI. */
export function runPipeline(input: string, options: { refresh?: boolean; signal?: AbortSignal } = {}) {
  return requestJson<PipelineRun>("/investigate", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ input, refresh: options.refresh ?? false }),
    signal: options.signal,
  });
}

export function listRuns() {
  return requestJson<SavedRunSummary[]>("/runs");
}

export function getRun(id: string) {
  return requestJson<PipelineRun>(`/runs/${encodeURIComponent(id)}`);
}
