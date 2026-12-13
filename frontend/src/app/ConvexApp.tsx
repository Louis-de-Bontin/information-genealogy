import { useMutation } from "convex/react";
import { useRef, useState, type FormEvent } from "react";
import { api } from "../../../convex/_generated/api";
import type { Id } from "../../../convex/_generated/dataModel";
import { startWorkerRun } from "../api/worker";
import { convexUrl } from "../config";
import { cachedCases, stageCase, type CachedCase } from "../investigation/cases";
import { InvestigationProgressPanel } from "../investigation/InvestigationProgressPanel";
import type { PlaybackProgress } from "../investigation/investigationProgress";
import { InvestigationShell } from "../investigation/InvestigationShell";
import { createSubmitFlightGuard } from "../investigation/submitFlight";
import { AppChrome } from "./AppChrome";
import { LiveInvestigation } from "./LiveInvestigation";

type RunMode =
  | { kind: "cached"; data: CachedCase; count: number }
  | { kind: "live"; investigationId: Id<"investigations">; input: string; count: number; startedAt: number };

/** Convex mode: startInvestigation, then the backend worker publishes batches the UI subscribes to. */
export function ConvexApp() {
  const [query, setQuery] = useState("");
  const [hint, setHint] = useState("");
  const [run, setRun] = useState<RunMode>({ kind: "cached", data: stageCase, count: 0 });
  const [investigating, setInvestigating] = useState(false);
  const [playbackProgress, setPlaybackProgress] = useState<PlaybackProgress | null>(null);
  const activeLiveId = useRef<Id<"investigations"> | null>(null);
  const submitFlight = useRef(createSubmitFlightGuard());

  const startInvestigation = useMutation(api.investigations.startInvestigation);
  const cancelInvestigation = useMutation(api.investigations.cancelInvestigation);

  function releaseSubmit() {
    submitFlight.current.release();
    setInvestigating(false);
    setPlaybackProgress(null);
  }

  async function cancelActive() {
    if (!activeLiveId.current) return;
    const id = activeLiveId.current;
    activeLiveId.current = null;
    try {
      await cancelInvestigation({ investigationId: id });
    } catch {
      /* best effort */
    }
  }

  function openCached(id: string) {
    if (investigating) return;
    const data = cachedCases.find((item) => item.id === id);
    if (!data) return;
    void cancelActive();
    setQuery("");
    setHint("");
    releaseSubmit();
    setRun((current) => ({ kind: "cached", data, count: current.count + 1 }));
  }

  function cancelRunning() {
    void cancelActive();
    activeLiveId.current = null;
    releaseSubmit();
    setRun({ kind: "cached", data: stageCase, count: Date.now() });
    setHint("Investigation cancelled.");
  }

  function handlePlaybackProgress(progress: PlaybackProgress) {
    setPlaybackProgress(progress);
    if (progress.status === "ready" || progress.status === "failed") {
      releaseSubmit();
    }
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const trimmed = query.trim();
    if (!trimmed || !submitFlight.current.tryAcquire()) return;
    setInvestigating(true);
    setPlaybackProgress(null);
    await cancelActive();
    try {
      const { investigationId, reused } = await startInvestigation({ input: trimmed });
      activeLiveId.current = investigationId;
      setHint("");
      const startedAt = Date.now();
      setRun({ kind: "live", investigationId, input: trimmed, count: startedAt, startedAt });
      if (!reused) {
        startWorkerRun({ investigationId, input: trimmed, reused: false }).catch((error: unknown) => {
          setHint(error instanceof Error ? error.message : "Worker request failed");
          releaseSubmit();
        });
      }
    } catch (error: unknown) {
      const message = error instanceof Error ? error.message : "Request failed";
      setHint(`Could not start the investigation: ${message}. Check that Convex dev is running (${convexUrl}).`);
      releaseSubmit();
    }
  }

  const showProgress =
    investigating && run.kind === "live" && playbackProgress?.status !== "ready" && playbackProgress?.status !== "failed";

  return (
    <AppChrome
      query={query}
      setQuery={setQuery}
      hint={hint}
      notice={run.kind === "cached" ? run.data.notice : "Sources arriving"}
      status={investigating ? "Investigating…" : "Convex live"}
      busy={investigating}
      onCancel={investigating ? cancelRunning : undefined}
      cases={cachedCases.map(({ id, label }) => ({ id, label }))}
      activeCaseId={run.kind === "cached" ? run.data.id : "live"}
      onSubmit={submit}
      onPickCase={openCached}
    >
      {run.kind === "cached" ? (
        <InvestigationShell key={run.count} data={run.data} autoPlay={run.count > 0} sidebar={null} revision={run.data.revision} graphKey={run.data.revision.id} />
      ) : (
        <>
          {showProgress ? (
            <InvestigationProgressPanel
              input={run.input}
              startedAt={run.startedAt}
              mode="convex"
              playback={playbackProgress}
            />
          ) : null}
          <LiveInvestigation
            key={run.count}
            investigationId={run.investigationId}
            input={run.input}
            onLoadDemo={() => openCached(stageCase.id)}
            onPlaybackProgress={handlePlaybackProgress}
          />
        </>
      )}
    </AppChrome>
  );
}