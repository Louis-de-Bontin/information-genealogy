import { useMutation, useQuery } from "convex/react";
import { lazy, Suspense, useCallback, useEffect, useMemo, useRef, useState, type FormEvent, type ReactNode } from "react";
import { api } from "../../convex/_generated/api";
import type { Id } from "../../convex/_generated/dataModel";
import { cachedCases, findCachedCase, stageCase, type CachedCase } from "./cases";
import { EvidencePanel } from "./EvidencePanel";
import { startWorkerRun } from "./investigationApi";
import { connectionStyle, sourceStyle } from "./sourceStyle";
import { dateLabel, fullDateLabel, projectAtTime, type PlaybackRevision } from "./story";
import { PlaybackControls, TimelineControls } from "./TimelineControls";
import { useStoryController } from "./useStoryController";

const GraphCanvas = lazy(() => import("./GraphCanvas"));

type RunMode =
  | { kind: "cached"; data: CachedCase; count: number }
  | { kind: "live"; investigationId: Id<"investigations">; input: string; count: number };

export function App({ convexEnabled = false }: { convexEnabled?: boolean }) {
  return convexEnabled ? <ConvexApp /> : <OfflineApp />;
}

function OfflineApp() {
  const [query, setQuery] = useState("");
  const [hint, setHint] = useState("");
  const [run, setRun] = useState<RunMode>({ kind: "cached", data: stageCase, count: 0 });

  function openCached(data: CachedCase) {
    setQuery("");
    setHint("");
    setRun((current) => ({ kind: "cached", data, count: current.count + 1 }));
  }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const trimmed = query.trim();
    if (!trimmed) return;
    const cached = findCachedCase(trimmed);
    if (cached) openCached(cached);
    else setHint("Live search needs Convex (CONVEX_URL / VITE_CONVEX_URL). Use the cached cases below.");
  }

  return (
    <AppChrome
      query={query}
      setQuery={setQuery}
      hint={hint}
      notice={run.kind === "cached" ? run.data.notice : ""}
      mastheadStatus="Cached replay"
      activeCaseId={run.kind === "cached" ? run.data.id : "live"}
      onSubmit={submit}
      onPickCase={openCached}
    >
      {run.kind === "cached" ? (
        <CachedInvestigation key={run.count} data={run.data} autoPlay={run.count > 0} sidebar={null} />
      ) : null}
    </AppChrome>
  );
}

function ConvexApp() {
  const [query, setQuery] = useState("");
  const [hint, setHint] = useState("");
  const [run, setRun] = useState<RunMode>({ kind: "cached", data: stageCase, count: 0 });
  const activeLiveId = useRef<Id<"investigations"> | null>(null);

  const startInvestigation = useMutation(api.investigations.startInvestigation);
  const cancelInvestigation = useMutation(api.investigations.cancelInvestigation);

  function openCached(data: CachedCase) {
    if (activeLiveId.current) {
      void cancelInvestigation({ investigationId: activeLiveId.current });
      activeLiveId.current = null;
    }
    setQuery("");
    setHint("");
    setRun((current) => ({ kind: "cached", data, count: current.count + 1 }));
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const trimmed = query.trim();
    if (!trimmed) return;

    if (activeLiveId.current) {
      try {
        await cancelInvestigation({ investigationId: activeLiveId.current });
      } catch {
        /* best effort */
      }
      activeLiveId.current = null;
    }

    try {
      const { investigationId, reused } = await startInvestigation({ input: trimmed });
      activeLiveId.current = investigationId;
      setHint("");
      setRun({ kind: "live", investigationId, input: trimmed, count: Date.now() });
      if (!reused) {
        void startWorkerRun({ investigationId, input: trimmed, reused: false }).catch((error: unknown) => {
          const message = error instanceof Error ? error.message : "Worker request failed";
          setHint(message);
        });
      }
    } catch (error: unknown) {
      const message = error instanceof Error ? error.message : "Request failed";
      setHint(`Could not start the investigation: ${message}. Check that Convex dev is running (${import.meta.env.VITE_CONVEX_URL || __APP_CONVEX_URL__ || "CONVEX_URL"}).`);
    }
  }

  const notice = run.kind === "cached" ? run.data.notice : "Sources arriving";

  return (
    <AppChrome
      query={query}
      setQuery={setQuery}
      hint={hint}
      notice={notice}
      mastheadStatus="Live search"
      activeCaseId={run.kind === "cached" ? run.data.id : "live"}
      onSubmit={submit}
      onPickCase={openCached}
    >
      {run.kind === "cached" ? (
        <CachedInvestigation key={run.count} data={run.data} autoPlay={run.count > 0} sidebar={null} />
      ) : (
        <LiveInvestigation key={run.count} investigationId={run.investigationId} input={run.input} />
      )}
    </AppChrome>
  );
}

function AppChrome({
  children,
  query,
  setQuery,
  hint,
  notice,
  mastheadStatus,
  activeCaseId,
  onSubmit,
  onPickCase,
}: {
  children: ReactNode;
  query: string;
  setQuery: (value: string) => void;
  hint: string;
  notice: string;
  mastheadStatus: string;
  activeCaseId: string;
  onSubmit: (event: FormEvent<HTMLFormElement>) => void;
  onPickCase: (data: CachedCase) => void;
}) {
  return (
    <div className="app-shell">
      <header className="masthead">
        <div className="brand">
          <span className="brand-icon" aria-hidden="true"><i /><i /><i /></span>
          <span>Information <strong>Genealogy</strong></span>
        </div>
        <form className="query-form masthead-search" onSubmit={onSubmit}>
          <label htmlFor="investigation-query" className="sr-only">Enter a claim or source URL</label>
          <input
            id="investigation-query"
            name="investigation-query"
            type="search"
            autoComplete="off"
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder="Paste a claim or source URL"
          />
          <button type="submit">Investigate <span aria-hidden="true">↗</span></button>
        </form>
        <div className="cache-status"><i aria-hidden="true" /> {mastheadStatus}</div>
      </header>
      <div className="masthead-meta">
        <div className="case-switch" aria-label="Cached cases">
          {cachedCases.map((item) => (
            <button key={item.id} type="button" aria-pressed={item.id === activeCaseId} onClick={() => onPickCase(item)}>
              {item.label}
            </button>
          ))}
        </div>
        {hint ? <p role="status" className="query-hint">{hint}</p> : notice ? <p className="fixture-notice">{notice}</p> : null}
      </div>
      {children}
    </div>
  );
}

function CachedInvestigation({ data, autoPlay, sidebar }: { data: CachedCase; autoPlay: boolean; sidebar: ReactNode }) {
  return (
    <InvestigationShell data={data} sidebar={sidebar} revision={data.revision} autoPlay={autoPlay} graphKey={data.revision.id} />
  );
}

function LiveInvestigation({
  investigationId,
  input,
}: {
  investigationId: Id<"investigations">;
  input: string;
}) {
  const bundle = useQuery(api.investigations.getPlayback, { investigationId });
  const latest = useMemo((): PlaybackRevision | null => {
    if (!bundle) return null;
    return {
      id: `${investigationId}@${bundle.revision}`,
      playback: bundle.playback,
    };
  }, [bundle, investigationId]);

  const empty: PlaybackRevision = useMemo(() => ({
    id: `${investigationId}@0`,
    playback: {
      investigation: { id: investigationId, question: input, claim: null, status: "queued" },
      nodes: [],
      edges: [],
      milestones: [],
      reaction: { status: "pending", buckets: [] },
      conclusion: null,
    },
  }), [investigationId, input]);

  if (!latest) {
    return <p className="fixture-notice connecting" role="status">Connecting to investigation…</p>;
  }

  const shellData: CachedCase = {
    id: "live",
    label: "Live investigation",
    notice: "Sources arriving",
    revision: latest,
  };

  return (
    <InvestigationShell
      data={shellData}
      sidebar={null}
      revision={latest}
      autoPlay={false}
      graphKey={investigationId}
      bootstrapRevision={empty}
    />
  );
}

function InvestigationShell({
  data,
  sidebar,
  revision,
  autoPlay,
  graphKey,
  bootstrapRevision,
}: {
  data: CachedCase;
  sidebar: ReactNode;
  revision: PlaybackRevision;
  autoPlay: boolean;
  graphKey: string;
  bootstrapRevision?: PlaybackRevision;
}) {
  const latestRef = useRef(revision);
  latestRef.current = revision;
  const controller = useStoryController(revision, autoPlay, bootstrapRevision);
  const { story, playback, cursor, pause, applyPreview } = controller;

  useEffect(() => {
    if (autoPlay) return;
    applyPreview(latestRef.current);
  }, [revision.id, revision.playback.nodes.length, revision.playback.edges.length, revision.playback.milestones.length, revision.playback.investigation.status, applyPreview, autoPlay]);

  const [selectedId, setSelectedId] = useState<string>();
  const [hoveredId, setHoveredId] = useState<string>();
  const layoutSpan = useRef<{ start: number; end: number } | null>(null);

  const selection = useMemo(() => projectAtTime(story, playback.reaction, cursor), [story, playback.reaction, cursor]);
  const { answers, activeEvent, visibleNodes, visibleEdges, reaction, featured } = selection;
  const active = answers.at(-1);
  const availableNodes = [...visibleNodes, ...story.undatedNodes];
  const nodeIndex = useMemo(() => new Map(playback.nodes.map((node) => [node.id, node])), [playback.nodes]);

  const datedAt = useMemo(() => {
    return playback.nodes
      .map((node) => node.at)
      .filter((at): at is number => at !== null && Number.isFinite(at));
  }, [playback.nodes]);

  if (datedAt.length) {
    const min = Math.min(...datedAt);
    const max = Math.max(...datedAt);
    const pad = Math.max(86_400_000 * 30, (max - min) * 0.2);
    const prev = layoutSpan.current;
    if (!prev) {
      layoutSpan.current = { start: min, end: max + pad };
    } else {
      layoutSpan.current = {
        start: Math.min(prev.start, min),
        end: Math.max(prev.end, max + pad),
      };
    }
  }

  const ready = playback.investigation.status === "ready";
  const graphStart = ready ? story.start : (layoutSpan.current?.start ?? story.start);
  const graphEnd = ready ? story.end : (layoutSpan.current?.end ?? story.end);

  const focused = availableNodes.find((node) => node.id === selectedId) ?? featured ?? availableNodes[0];
  const hover = visibleNodes.find((node) => node.id === hoveredId);

  const selectSource = useCallback((id: string) => {
    pause();
    setHoveredId(undefined);
    setSelectedId(id);
  }, [pause]);

  function seek(timestamp: number) {
    setHoveredId(undefined);
    setSelectedId(undefined);
    controller.seek(timestamp);
  }

  function togglePlayback() {
    setHoveredId(undefined);
    if (!ready && playback.investigation.status !== "failed") return;
    controller.toggle();
  }

  return (
    <main className="investigation">
      <aside className="narrative" aria-label="Question and answer history">
        {sidebar}
        <div className="question">
          <p className="kicker">Investigation</p>
          <h1>{data.id === "mario" ? "How did the reported briefings become a viral claim?" : playback.investigation.question}</h1>
          {data.id === "mario" ? (
            <a className="source-link question-link" href={data.revision.playback.investigation.question}
              target="_blank" rel="noreferrer">Open the input post ↗</a>
          ) : null}
        </div>
        {playback.investigation.status === "failed" && playback.investigation.error ? (
          <p role="alert" className="query-hint">{playback.investigation.error}</p>
        ) : null}
        <section key={active?.id ?? "opening"} className="current-answer" aria-live="polite">
          <div className="answer-date">
            <i aria-hidden="true" />
            <span>{active ? fullDateLabel.format(active.at) : "Source evidence"}</span>
          </div>
          <h2>{active?.title ?? "Sources found"}</h2>
          <p className="answer-text">{active?.answer ?? "The available sources are listed with their evidence."}</p>
          {active?.detail ? <p className="answer-context">{active.detail}</p> : null}
        </section>
        <div className="narrative-controls">
          {story.hasTimeline && ready ? <PlaybackControls playing={controller.playing} atEnd={controller.atEnd} onToggle={togglePlayback} /> : null}
          {controller.updateAvailable ? <button type="button" onClick={() => {
            setSelectedId(undefined);
            setHoveredId(undefined);
            controller.replayLatest();
          }}>Replay latest</button> : null}
        </div>
        {answers.length > 1 ? (
          <section className="answer-history" aria-label="Earlier updates">
            <h2 className="kicker">Earlier updates</h2>
            {answers.slice(0, -1).reverse().map((beat) => (
              <button type="button" className="history-link" key={beat.id} onClick={() => seek(beat.at)}>
                <time>{dateLabel.format(beat.at)}</time>
                <span>{beat.answer}</span>
              </button>
            ))}
          </section>
        ) : null}
      </aside>

      <EvidencePanel playback={playback} event={activeEvent} focus={hover ?? focused} hovering={Boolean(hover)}
        nodes={visibleNodes} availableNodes={availableNodes} nodeIndex={nodeIndex} edges={visibleEdges}
        reaction={reaction} wordingPair={activeEvent ? data.wordingPairs?.[activeEvent.id] : undefined}
        onSelect={selectSource} />

      <section className="theatre" aria-label="Provenance graph and playback">
        <div className="theatre-header">
          <div>
            <p className="kicker">Provenance</p>
            <h2>Source timeline</h2>
          </div>
          <div className="graph-stats">
            <span><b>{visibleNodes.length}</b> {visibleNodes.length === 1 ? "source" : "sources"}</span>
            <span><b>{visibleEdges.length}</b> {visibleEdges.length === 1 ? "link" : "links"}</span>
          </div>
        </div>
        <div className="sky">
          <Suspense fallback={<div className="graph-stage"><p className="graph-fallback" role="status">Loading 3D timeline</p></div>}>
            <GraphCanvas
              key={graphKey}
              nodes={story.datedNodes}
              edges={story.edges}
              edgeDates={story.edgeDates}
              playing={controller.playing}
              start={graphStart}
              end={graphEnd}
              cursor={cursor}
              focused={focused}
              onSelect={selectSource}
              onHover={setHoveredId}
              onExplore={pause}
            />
          </Suspense>
          <TimelineControls story={story} cursor={cursor} activeChapterAt={activeEvent?.at} onSeek={seek} />
        </div>
        <div className="plot-legend" aria-label="Graph legend">
          <div className="legend-row">
            <strong>Sources</strong>
            {Object.values(sourceStyle)
              .filter((item) => playback.nodes.some((node) => sourceStyle[node.sourceType] === item))
              .map((item) => (
                <span key={item.label}><i className="legend-star" style={{ color: item.color }} />{item.label}</span>
              ))}
          </div>
          <div className="legend-row">
            <strong>Links</strong>
            {Object.entries(connectionStyle).map(([kind, style]) => (
              <span key={kind}><i className="legend-link" data-kind={kind} style={{ color: style.color }} />{style.label}</span>
            ))}
          </div>
        </div>
      </section>
    </main>
  );
}