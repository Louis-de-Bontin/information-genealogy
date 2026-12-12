import { useCallback, useEffect, useRef, useState, type FormEvent } from "react";
import { getHealth, getRun, listRuns, runPipeline, type ApiHealth, type SavedRunSummary } from "../api/pipeline";
import { cachedCases, type CachedCase } from "../investigation/cases";
import { InvestigationShell } from "../investigation/InvestigationShell";
import { caseFromRun } from "../investigation/runCase";
import { AppChrome, type CaseOption } from "./AppChrome";

type View =
  | { kind: "idle" }
  | { kind: "running"; input: string; startedAt: number }
  | { kind: "case"; data: CachedCase; input?: string; count: number };

/** No Convex: every claim runs live through FastAPI -> Exa -> AI layer. */
export function LocalApp() {
  const [query, setQuery] = useState("");
  const [hint, setHint] = useState("");
  const [view, setView] = useState<View>({ kind: "idle" });
  const [health, setHealth] = useState<ApiHealth | "offline" | null>(null);
  const [runs, setRuns] = useState<SavedRunSummary[]>([]);
  const counter = useRef(0);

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

  function show(data: CachedCase, input?: string) {
    counter.current += 1;
    setView({ kind: "case", data, input, count: counter.current });
    const url = new URL(window.location.href);
    url.searchParams.set("run", data.id.replace(/^run:/, ""));
    window.history.replaceState(null, "", url);
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const input = query.trim();
    if (!input || view.kind === "running") return;
    setHint("");
    setView({ kind: "running", input, startedAt: Date.now() });
    try {
      const run = await runPipeline(input);
      setQuery("");
      show(caseFromRun(run), input);
      if (run.warnings.length) setHint(run.warnings.join(" "));
      refreshRuns();
    } catch (error: unknown) {
      setView({ kind: "idle" });
      setHint(error instanceof Error ? error.message : "Pipeline run failed");
    }
  }

  async function pick(id: string) {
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

  const ready = health && health !== "offline" && health.exa === "live";
  const status = health === null
    ? "Checking API…"
    : health === "offline"
      ? "API offline"
      : health.exa !== "live"
        ? "EXA_API_KEY missing"
        : `Exa live · ${health.judge === "grok" ? "Grok judge" : "rule-based judge"}`;

  return (
    <AppChrome
      query={query}
      setQuery={setQuery}
      hint={hint}
      notice={view.kind === "case" ? view.data.notice : ""}
      status={view.kind === "running" ? "Tracing…" : status}
      statusTone={ready ? "ok" : "warn"}
      busy={view.kind === "running"}
      cases={options}
      activeCaseId={view.kind === "case" ? view.data.id : ""}
      onSubmit={submit}
      onPickCase={(id) => void pick(id)}
    >
      {view.kind === "case" ? (
        <InvestigationShell
          key={view.count}
          data={view.data}
          input={view.input}
          autoPlay
          sidebar={null}
          revision={view.data.revision}
          graphKey={view.data.revision.id}
        />
      ) : view.kind === "running" ? (
        <RunningState input={view.input} startedAt={view.startedAt} />
      ) : (
        <IdleState health={health} />
      )}
    </AppChrome>
  );
}

const STEPS = [
  { after: 0, label: "Planning Exa searches" },
  { after: 3, label: "Searching Exa: main, recent and origin windows" },
  { after: 15, label: "Grok is quoting each page" },
  { after: 40, label: "Grok is judging lineage between sources" },
  { after: 80, label: "Grok is writing the finding" },
];

function RunningState({ input, startedAt }: { input: string; startedAt: number }) {
  const [now, setNow] = useState(Date.now());
  useEffect(() => {
    const timer = window.setInterval(() => setNow(Date.now()), 1000);
    return () => window.clearInterval(timer);
  }, []);
  const seconds = Math.floor((now - startedAt) / 1000);
  const current = STEPS.filter((step) => seconds >= step.after).at(-1);
  return (
    <main className="pipeline-state" aria-live="polite">
      <p className="kicker">Tracing</p>
      <h1>{input}</h1>
      <ol className="pipeline-steps">
        {STEPS.map((step) => (
          <li key={step.label} data-state={step === current ? "active" : seconds >= step.after ? "done" : "todo"}>
            {step.label}
          </li>
        ))}
      </ol>
      <p className="pipeline-elapsed">{seconds}s elapsed · a fresh run usually takes 1–2 minutes</p>
    </main>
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
      ) : health && health.exa !== "live" ? (
        <p className="query-hint">Set EXA_API_KEY in the repo .env and restart the API.</p>
      ) : null}
    </main>
  );
}
