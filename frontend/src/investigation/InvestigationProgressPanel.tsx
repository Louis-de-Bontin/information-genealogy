import { useEffect, useState } from "react";
import {
  CHECKING_EXISTING_LABEL,
  investigationStage,
  type PlaybackProgress,
  stageSteps,
} from "./investigationProgress";

export function InvestigationProgressPanel({
  input,
  startedAt,
  mode,
  playback,
  checking = false,
}: {
  input: string;
  startedAt: number;
  mode: "local" | "convex";
  playback: PlaybackProgress | null;
  checking?: boolean;
}) {
  const [now, setNow] = useState(Date.now());
  useEffect(() => {
    const timer = window.setInterval(() => setNow(Date.now()), 1000);
    return () => window.clearInterval(timer);
  }, []);

  const elapsedSec = Math.floor((now - startedAt) / 1000);
  const stage = checking ? "searching" : investigationStage(mode, elapsedSec, playback);
  const steps = checking
    ? [{ key: "checking" as const, label: CHECKING_EXISTING_LABEL, state: "active" as const }, ...stageSteps("searching").map((s) => ({ ...s, state: "todo" as const }))]
    : [{ key: "checking" as const, label: CHECKING_EXISTING_LABEL, state: "done" as const }, ...stageSteps(stage)];

  return (
    <main className="pipeline-state investigation-progress-panel" aria-live="polite">
      <div className="investigation-progress-header">
        <span className="progress-spinner" aria-hidden="true" />
        <div>
          <p className="kicker">Investigating…</p>
          <p className="investigation-stage-current">
            {checking ? CHECKING_EXISTING_LABEL : steps.find((s) => s.state === "active")?.label}
          </p>
        </div>
      </div>
      <h1>{input}</h1>
      <ol className="pipeline-steps">
        {steps.map((step) => (
          <li key={step.key} data-state={step.state}>
            {step.label}
          </li>
        ))}
      </ol>
      <p className="pipeline-elapsed">{elapsedSec}s elapsed · runs often take 1–2 minutes</p>
    </main>
  );
}