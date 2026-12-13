import { useCallback, useEffect, useRef, useState, type FormEvent } from "react";
import {
  extendLocalRun,
  matchInvestigation,
  type MatchResult,
} from "../api/match";
import { MATCH_CLIENT_TIMEOUT_MS } from "../api/matchConstants";
import { getHealth, getRun, listRuns, runPipeline, type ApiHealth, type SavedRunSummary } from "../api/pipeline";
import { cachedCases, stageCase, type CachedCase } from "../investigation/cases";
import { InvestigationProgressPanel } from "../investigation/InvestigationProgressPanel";
import { InvestigationShell } from "../investigation/InvestigationShell";
import { MatchBanner } from "../investigation/MatchBanner";
import { caseFromPlayback, caseFromRun } from "../investigation/runCase";
import type { InvestigationPlayback } from "../../../contracts/playback-contract";
import { createSubmitFlightGuard } from "../investigation/submitFlight";
import { AppChrome, type CaseOption } from "./AppChrome";

type View =
  | { kind: "idle" }
  | { kind: "checking"; input: string; startedAt: number }
  | { kind: "running"; input: string; startedAt: number }
  | { kind: "case"; data: CachedCase; input?: string; count: number; focusNodeId?: string };

/** No Convex: every claim runs live through FastAPI -> Exa -> AI layer. */
export function LocalApp() {
  const [query, setQuery] = useState("");
  const [hint, setHint] = useState("");
  const [view, setView] = useState<View>({ kind: "idle" });
  const [health, setHealth] = useState<ApiHealth | "offline" | null>(null);
  const [runs, setRuns] = useState<SavedRunSummary[]>([]);
  const [investigating, setInvestigating] = useState(false);
  const [pendingMatch, setPendingMatch] = useState<{ input: string; match: MatchResult } | null>(null);
  const counter = useRef(0);
  const submitFlight = useRef(createSubmitFlightGuard());
  const abortRef = useRef<AbortController | null>(null);
  const userCancelledRef = useRef(false);

  const refreshRuns = useCallback(() => {
    listRuns().then(setRuns).catch(() => setRuns([]));
  }, []);

  useEffect(() => {
    getHealth().then(setHealth).catch(() => setHealth("offline"));
    refreshRuns();
    const linked = new URLSearchParams(window.location.search).get("run");
    if (linked) void pick(linked.includes(":") ? linked : `run:${linked}`);
    // eslint-disable-next-line react-hooks/exhaustive-deps -- run once on load
  }, [refreshRuns]);

  function releaseSubmit() {
    submitFlight.current.release();
    abortRef.current = null;
    setInvestigating(false);
  }

  function show(data: CachedCase, input?: string) {
    counter.current += 1;
    setView({ kind: "case", data, input, count: counter.current });
    const url = new URL(window.location.href);
    url.searchParams.set("run", data.id.replace(/^run:/, ""));
    window.history.replaceState(null, "", url);
  }

  function cancelRunning() {
    userCancelledRef.current = true;
    abortRef.current?.abort();
    releaseSubmit();
    setView({ kind: "idle" });
    setHint("Investigation cancelled.");
  }

  async function runPipelineFresh(input: string, refresh = false) {
    userCancelledRef.current = false;
    setPendingMatch(null);
    setInvestigating(true);
    setView({ kind: "running", input, startedAt: Date.now() });
    const controller = new AbortController();
    abortRef.current = controller;
    const timeout = window.setTimeout(() => controller.abort(), 120_000);
    try {
      const run = await runPipeline(input, { signal: controller.signal, refresh });
      setQuery("");
      show(caseFromRun(run), input);
      if (run.warnings.length) setHint(run.warnings.join(" "));
      refreshRuns();
    } catch (error: unknown) {
      if (userCancelledRef.current) {
        return;
      }
      const timedOut = error instanceof Error && error.name === "AbortError";
      if (timedOut) {
        show(stageCase, input);
        setHint("Timed out after 120s. Showing cached demo replay instead.");
      } else {
        setView({ kind: "idle" });
        setHint(error instanceof Error ? error.message : "Pipeline run failed");
      }
    } finally {
      window.clearTimeout(timeout);
      releaseSubmit();
    }
  }

  function openMatchGraph(match: MatchResult, input: string) {
    const playback = match.playback as InvestigationPlayback | undefined;
    const runId = match.investigationId;
    if (!playback || !runId) return;
    setPendingMatch(null);
    releaseSubmit();
    setQuery("");
    counter.current += 1;
    setView({
      kind: "case",
      data: caseFromPlayback(runId, input, playback),
      input,
      count: counter.current,
      focusNodeId: match.nodeId,
    });
  }

  async function extendVariant(match: MatchResult, input: string) {
    if (!match.investigationId || !match.ancestorClaim || !match.claim) return;
    setPendingMatch(null);
    setInvestigating(true);
    setView({ kind: "running", input, startedAt: Date.now() });
    try {
      const { playback } = await extendLocalRun({
        investigationId: match.investigationId,
        input,
        ancestorClaim: match.ancestorClaim,
        newClaim: match.claim,
      });
      setQuery("");
      show(caseFromPlayback(match.investigationId, input, playback as InvestigationPlayback), input);
      refreshRuns();
    } catch (error: unknown) {
      setView({ kind: "idle" });
      setHint(error instanceof Error ? error.message : "Variant extension failed");
    } finally {
      releaseSubmit();
    }
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const input = query.trim();
    if (!input || !submitFlight.current.tryAcquire()) return;
    setHint("");
    setPendingMatch(null);
    const startedAt = Date.now();
    setInvestigating(true);
    setView({ kind: "checking", input, startedAt });
    const matchController = new AbortController();
    const matchTimeout = window.setTimeout(() => matchController.abort(), MATCH_CLIENT_TIMEOUT_MS);
    let match: MatchResult = { kind: "fresh" };
    try {
      match = await matchInvestigation(input, { signal: matchController.signal });
    } catch {
      match = { kind: "fresh", reason: "Matcher unavailable" };
    } finally {
      window.clearTimeout(matchTimeout);
    }

    if (match.kind === "url_hit" || match.kind === "same" || match.kind === "variant") {
      setPendingMatch({ input, match });
      setView({ kind: "idle" });
      submitFlight.current.release();
      setInvestigating(false);
      return;
    }

    submitFlight.current.release();
    setInvestigating(false);
    if (!submitFlight.current.tryAcquire()) return;
    await runPipelineFresh(input);
  }

  async function pick(id: string) {
    if (investigating) return;
    setHint("");
    const saved = cachedCases.find((item) => item.id === id);
    if (saved) {
      show(saved);
      return;
    }
    try {
      const run = await getRun(id.replace(/^run:/, ""));
      show(caseFromRun(run), run.input);
    } catch (error: unknown) {
      setHint(error instanceof Error ? error.message : "Could not load the saved run");
    }
  }

  const options: CaseOption[] = [
    ...runs.map((run) => ({ id: `run:${run.id}`, label: run.input })),
    ...cachedCases.map(({ id, label }) => ({ id, label })),
  ];

  const busy = investigating || pendingMatch !== null;
  const exaOk = health && health !== "offline" && health.exa !== "mock" && health.exa !== "missing_key" && health.exa !== "invalid";
  const status = busy
    ? "Investigating…"
    : health === null
      ? "Checking API…"
      : health === "offline"
        ? "API offline"
        : health.exa === "mock" || health.exa === "missing_key"
          ? "EXA_API_KEY missing (mock only)"
          : `Exa ${health.exa} · ${health.judge === "grok" ? "Grok judge" : "rule-based judge"}`;

  return (
    <AppChrome
      query={query}
      setQuery={setQuery}
      hint={hint}
      notice={view.kind === "case" ? view.data.notice : ""}
      status={status}
      statusTone={exaOk ? "ok" : "warn"}
      busy={busy}
      onCancel={view.kind === "running" || view.kind === "checking" ? cancelRunning : undefined}
      cases={options}
      activeCaseId={view.kind === "case" ? view.data.id : ""}
      onSubmit={submit}
      onPickCase={(id) => void pick(id)}
    >
      {pendingMatch ? (
        <MatchBanner
          match={pendingMatch.match}
          onOpenExisting={() => openMatchGraph(pendingMatch.match, pendingMatch.input)}
          onRunFresh={() => void runPipelineFresh(pendingMatch.input, true)}
          onAddVariant={
            pendingMatch.match.kind === "variant"
              ? () => void extendVariant(pendingMatch.match, pendingMatch.input)
              : undefined
          }
          onTraceSeparately={() => void runPipelineFresh(pendingMatch.input, true)}
        />
      ) : null}
      {view.kind === "case" ? (
        <InvestigationShell
          key={view.count}
          data={view.data}
          input={view.input}
          autoPlay
          sidebar={null}
          revision={view.data.revision}
          graphKey={view.data.revision.id}
          initialFocusNodeId={view.focusNodeId}
          onLoadDemo={() => show(stageCase)}
        />
      ) : view.kind === "checking" ? (
        <InvestigationProgressPanel input={view.input} startedAt={view.startedAt} mode="local" playback={null} checking />
      ) : view.kind === "running" ? (
        <InvestigationProgressPanel input={view.input} startedAt={view.startedAt} mode="local" playback={null} />
      ) : (
        <IdleState health={health} />
      )}
    </AppChrome>
  );
}

function IdleState({ health }: { health: ApiHealth | "offline" | null }) {
  return (
    <main className="pipeline-state">
      <p className="kicker">Start</p>
      <h1>Paste a claim or an article URL to trace where it came from.</h1>
      <p className="pipeline-elapsed">
        Each run searches the web with Exa, then the AI layer quotes every page, links each one to its earlier
        source, and writes a finding. Saved runs above open instantly.
      </p>
      {health === "offline" ? (
        <p className="query-hint">The API is not reachable. Start everything with <code>npm run dev</code> from the repo root.</p>
      ) : health && (health.exa === "mock" || health.exa === "missing_key") ? (
        <p className="query-hint">Set EXA_API_KEY in the repo .env (EXA_MODE defaults to replay) and restart the API.</p>
      ) : null}
    </main>
  );
}