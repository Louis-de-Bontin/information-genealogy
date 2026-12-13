import type { InvestigationPlayback } from "../../../contracts/playback-contract";
import type { PipelineRun } from "../api/pipeline";
import type { CachedCase } from "./cases";

/** Turn a pipeline result into the case shape the investigation view renders. */
export function caseFromRun(run: PipelineRun): CachedCase {
  const { playback } = run;
  const nodes = new Map(playback.nodes.map((node) => [node.id, node]));
  const answers: Record<string, string> = {};
  for (const milestone of playback.milestones) {
    const source = nodes.get(milestone.nodeIds.at(-1) ?? "");
    const quote = milestone.detail.trim();
    answers[milestone.id] = source && quote
      ? `${milestone.title}. ${source.publisher}: “${quote}”`
      : milestone.title;
  }

  const stats = run.stats;
  const parts = [
    "Live Exa",
    run.judge === "grok" ? "Grok judge" : "rule-based judge",
    stats ? `${stats.mentions} pages found · ${stats.nodes} kept` : `${playback.nodes.length} sources`,
    run.cached && Number.isFinite(run.savedAt) ? `saved ${new Date(run.savedAt).toLocaleString()}` : stats ? `${stats.seconds}s` : "",
  ].filter(Boolean);

  return {
    id: `run:${run.id}`,
    label: run.input,
    notice: parts.join(" · "),
    revision: { id: `run-${run.id}-${run.savedAt}`, playback, answers },
  };
}

export function caseFromPlayback(runId: string, input: string, playback: InvestigationPlayback): CachedCase {
  return {
    id: `run:${runId}`,
    label: input,
    notice: "Existing trace",
    revision: { id: `run-${runId}`, playback },
  };
}