import { useMutation } from "convex/react";
import { useRef, useState, type FormEvent } from "react";
import { api } from "../../../convex/_generated/api";
import type { Id } from "../../../convex/_generated/dataModel";
import { extendInvestigation, matchInvestigation, type MatchResult } from "../api/match";
import { MATCH_CLIENT_TIMEOUT_MS } from "../api/matchConstants";
import { startWorkerRun } from "../api/worker";
import { convexUrl } from "../config";
import { cachedCases, stageCase, type CachedCase } from "../investigation/cases";
import { InvestigationProgressPanel } from "../investigation/InvestigationProgressPanel";
import type { PlaybackProgress } from "../investigation/investigationProgress";
import { InvestigationShell } from "../investigation/InvestigationShell";
import { MatchBanner } from "../investigation/MatchBanner";
import { createSubmitFlightGuard } from "../investigation/submitFlight";
import { AppChrome } from "./AppChrome";
import { LiveInvestigation } from "./LiveInvestigation";

type RunMode =
  | { kind: "cached"; data: CachedCase; count: number }
  | {
      kind: "live";
      investigationId: Id<"investigations">;
      input: string;
      count: number;
      startedAt: number;
      focusNodeId?: string;
    };

/** Convex mode: match existing traces, then startInvestigation + worker publish. */
export function ConvexApp() {
  const [query, setQuery] = useState("");
  const [hint, setHint] = useState("");
  const [run, setRun] = useState<RunMode>({ kind: "cached", data: stageCase, count: 0 });
  const [investigating, setInvestigating] = useState(false);
  const [checking, setChecking] = useState(false);
  const [checkPanel, setCheckPanel] = useState<{ input: string; startedAt: number } | null>(null);
  const [pendingMatch, setPendingMatch] = useState<{ input: string; match: MatchResult } | null>(null);
  const [playbackProgress, setPlaybackProgress] = useState<PlaybackProgress | null>(null);
  const activeLiveId = useRef<Id<"investigations"> | null>(null);
  const submitFlight = useRef(createSubmitFlightGuard());

  const startInvestigation = useMutation(api.investigations.startInvestigation);
  const cancelInvestigation = useMutation(api.investigations.cancelInvestigation);

  function releaseSubmit() {
    submitFlight.current.release();
    setInvestigating(false);
    setChecking(false);
    setCheckPanel(null);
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
    if (investigating || checking) return;
    const data = cachedCases.find((item) => item.id === id);
    if (!data) return;
    void cancelActive();
    setQuery("");
    setHint("");
    setPendingMatch(null);
    releaseSubmit();
    setRun((current) => ({ kind: "cached", data, count: current.count + 1 }));
  }

  function cancelRunning() {
    void cancelActive();
    activeLiveId.current = null;
    setPendingMatch(null);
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

  async function startLiveInvestigation(input: string, options: { forceFresh?: boolean } = {}) {
    setPendingMatch(null);
    setInvestigating(true);
    setPlaybackProgress(null);
    await cancelActive();
    try {
      const { investigationId, reused } = await startInvestigation({
        input,
        forceFresh: options.forceFresh ?? false,
      });
      activeLiveId.current = investigationId;
      setHint("");
      const startedAt = Date.now();
      setRun({ kind: "live", investigationId, input, count: startedAt, startedAt });
      if (!reused) {
        startWorkerRun({ investigationId, input, reused: false }).catch((error: unknown) => {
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

  function openExistingFromMatch(match: MatchResult, input: string) {
    if (!match.investigationId) return;
    setPendingMatch(null);
    releaseSubmit();
    setQuery("");
    setHint("");
    const startedAt = Date.now();
    setRun({
      kind: "live",
      investigationId: match.investigationId as Id<"investigations">,
      input,
      count: startedAt,
      startedAt,
      focusNodeId: match.nodeId,
    });
    activeLiveId.current = match.investigationId as Id<"investigations">;
  }

  async function addVariantFromMatch(match: MatchResult, input: string) {
    if (!match.investigationId || !match.ancestorClaim || !match.claim) return;
    setPendingMatch(null);
    setInvestigating(true);
    setCheckPanel(null);
    const startedAt = Date.now();
    setRun({
      kind: "live",
      investigationId: match.investigationId as Id<"investigations">,
      input,
      count: startedAt,
      startedAt,
    });
    activeLiveId.current = match.investigationId as Id<"investigations">;
    try {
      await extendInvestigation({
        investigationId: match.investigationId,
        input,
        ancestorClaim: match.ancestorClaim,
        newClaim: match.claim,
      });
    } catch (error: unknown) {
      setHint(error instanceof Error ? error.message : "Variant extension failed");
      releaseSubmit();
    }
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const trimmed = query.trim();
    if (!trimmed || !submitFlight.current.tryAcquire()) return;
    setHint("");
    setPendingMatch(null);
    const startedAt = Date.now();
    setChecking(true);
    setCheckPanel({ input: trimmed, startedAt });
    const controller = new AbortController();
    const timeout = window.setTimeout(() => controller.abort(), MATCH_CLIENT_TIMEOUT_MS);
    let match: MatchResult = { kind: "fresh" };
    try {
      match = await matchInvestigation(trimmed, { signal: controller.signal });
    } catch {
      match = { kind: "fresh", reason: "Matcher unavailable" };
    } finally {
      window.clearTimeout(timeout);
      setChecking(false);
      setCheckPanel(null);
    }

    if (match.kind === "url_hit" || match.kind === "same" || match.kind === "variant") {
      setPendingMatch({ input: trimmed, match });
      submitFlight.current.release();
      return;
    }

    await startLiveInvestigation(trimmed);
  }

  async function runFreshFromBanner() {
    if (!pendingMatch) return;
    const input = pendingMatch.input;
    if (!submitFlight.current.tryAcquire()) return;
    await startLiveInvestigation(input, { forceFresh: true });
  }

  const showLiveProgress =
    investigating &&
    run.kind === "live" &&
    playbackProgress?.status !== "ready" &&
    playbackProgress?.status !== "failed";

  const busy = investigating || checking || pendingMatch !== null;

  return (
    <AppChrome
      query={query}
      setQuery={setQuery}
      hint={hint}
      notice={run.kind === "cached" ? run.data.notice : "Sources arriving"}
      status={investigating || checking ? "Investigating…" : "Convex live"}
      busy={busy}
      onCancel={investigating || checking ? cancelRunning : undefined}
      cases={cachedCases.map(({ id, label }) => ({ id, label }))}
      activeCaseId={run.kind === "cached" ? run.data.id : "live"}
      onSubmit={submit}
      onPickCase={openCached}
    >
      {checkPanel ? (
        <InvestigationProgressPanel
          input={checkPanel.input}
          startedAt={checkPanel.startedAt}
          mode="convex"
          playback={null}
          checking
        />
      ) : null}
      {pendingMatch ? (
        <MatchBanner
          match={pendingMatch.match}
          onOpenExisting={() => openExistingFromMatch(pendingMatch.match, pendingMatch.input)}
          onRunFresh={() => void runFreshFromBanner()}
          onAddVariant={
            pendingMatch.match.kind === "variant"
              ? () => void addVariantFromMatch(pendingMatch.match, pendingMatch.input)
              : undefined
          }
          onTraceSeparately={() => void runFreshFromBanner()}
        />
      ) : null}
      {run.kind === "cached" ? (
        <InvestigationShell
          key={run.count}
          data={run.data}
          autoPlay={run.count > 0}
          sidebar={null}
          revision={run.data.revision}
          graphKey={run.data.revision.id}
        />
      ) : (
        <>
          {showLiveProgress ? (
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
            focusNodeId={run.focusNodeId}
            onLoadDemo={() => openCached(stageCase.id)}
            onPlaybackProgress={handlePlaybackProgress}
          />
        </>
      )}
    </AppChrome>
  );
}