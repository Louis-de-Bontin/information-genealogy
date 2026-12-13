export const CHECKING_EXISTING_LABEL = "Checking existing investigations";

export const INVESTIGATION_STAGE_LABELS = {
  searching: "Searching the web",
  judging: "Judging sources",
  building: "Building the graph",
} as const;

export type InvestigationStage = keyof typeof INVESTIGATION_STAGE_LABELS;

export type PlaybackProgress = {
  status: "queued" | "researching" | "ready" | "failed" | null;
  nodeCount: number;
  edgeCount: number;
  revision: number;
};

export function investigationStage(
  mode: "local" | "convex",
  elapsedSec: number,
  playback: PlaybackProgress | null,
): InvestigationStage {
  if (mode === "local") {
    if (elapsedSec < 15) return "searching";
    return "judging";
  }

  const status = playback?.status ?? null;
  const nodeCount = playback?.nodeCount ?? 0;
  const edgeCount = playback?.edgeCount ?? 0;
  const revision = playback?.revision ?? 0;

  const skeletonArrived = status === "researching" && nodeCount > 0;
  const streaming =
    edgeCount > 0 || nodeCount > 1 || revision > 1;

  if (streaming) return "building";
  if (skeletonArrived || elapsedSec >= 15) return "judging";
  return "searching";
}

export function stageSteps(current: InvestigationStage): { key: InvestigationStage; label: string; state: "todo" | "active" | "done" }[] {
  const order: InvestigationStage[] = ["searching", "judging", "building"];
  const index = order.indexOf(current);
  return order.map((key, i) => ({
    key,
    label: INVESTIGATION_STAGE_LABELS[key],
    state: i < index ? "done" : i === index ? "active" : "todo",
  }));
}