import { useMutation, useQuery } from "convex/react";
import { lazy, Suspense, useCallback, useEffect, useMemo, useRef, useState, type FormEvent, type ReactNode } from "react";
import { api } from "../../convex/_generated/api";
import type { Id } from "../../convex/_generated/dataModel";
import { cachedCases, findCachedCase, stageCase, type CachedCase } from "./cases";
import { EvidencePanel } from "./EvidencePanel";
import { startWorkerRun } from "./investigationApi";
import { connectionKind, connectionStyle, sourceStyle } from "./sourceStyle";
import { fullDateLabel, projectAtTime, type PlaybackRevision } from "./story";
import { majorEventLabel, PlaybackControls, TimelineControls } from "./TimelineControls";
import { traceAround } from "./trace";
import { useStoryController } from "./useStoryController";

const GraphCanvas = lazy(() => import("./GraphCanvas"));

type RunMode =
  | { kind: "cached"; data: CachedCase; count: number; input?: string }
  | { kind: "live"; investigationId: Id<"investigations">; input: string; count: number };

export function App({ convexEnabled = false }: { convexEnabled?: boolean }) {
  return convexEnabled ? <ConvexApp /> : <OfflineApp />;
}

function OfflineApp() {
  const [query, setQuery] = useState("");
  const [hint, setHint] = useState("");
  const [run, setRun] = useState<RunMode>({ kind: "cached", data: stageCase, count: 0 });

  function openCached(data: CachedCase, input?: string) {
    setQuery("");
    setHint("");
    setRun((current) => ({ kind: "cached", data, input, count: current.count + 1 }));
  }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const trimmed = query.trim();
    if (!trimmed) return;
    const cached = findCachedCase(trimmed);
    if (cached) openCached(cached, query);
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
        <CachedInvestigation key={run.count} data={run.data} input={run.input} autoPlay={run.count > 0} sidebar={null} />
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
        <CachedInvestigation key={run.count} data={run.data} input={run.input} autoPlay={run.count > 0} sidebar={null} />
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

function CachedInvestigation({ data, input, autoPlay, sidebar }: { data: CachedCase; input?: string; autoPlay: boolean; sidebar: ReactNode }) {
  return (
    <InvestigationShell data={data} input={input} sidebar={sidebar} revision={data.revision} autoPlay={autoPlay} graphKey={data.revision.id} />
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
      input={input}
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
  input,
  sidebar,
  revision,
  autoPlay,
  graphKey,
  bootstrapRevision,
}: {
  data: CachedCase;
  input?: string;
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

  const nodeIndex = useMemo(() => new Map(
    [...story.datedNodes, ...story.undatedNodes].map((node) => [node.id, node]),
  ), [story]);
  const hover = visibleNodes.find((node) => node.id === hoveredId);
  const tracedSource = hover ?? availableNodes.find((node) => node.id === selectedId);
  const graphFocus = tracedSource ?? (activeEvent?.kind === "finding" ? undefined : featured);
  const trace = useMemo(() => tracedSource && {
    sourceId: tracedSource.id,
    links: traceAround(tracedSource.id, story.edges, nodeIndex, story.edgeDates, cursor),
  }, [tracedSource, story, nodeIndex, cursor]);
  const signal = activeEvent && majorEventLabel(activeEvent.kind) ? activeEvent : undefined;
  const request = input ?? playback.investigation.question;
  const claim = playback.investigation.claim;
  const requestUrl = /^https?:\/\/\S+$/i.test(request.trim()) ? request.trim() : undefined;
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
        <header className="question">
          <p className="kicker">Prompt</p>
          <h1 className={requestUrl ? "prompt-url" : undefined}>
            {requestUrl ? <a href={requestUrl} target="_blank" rel="noreferrer">{request}</a> : request}
          </h1>
          {claim && claim.trim().toLowerCase() !== request.trim().toLowerCase() ? (
            <div className="traced-claim">
              <p className="kicker">Claim being traced</p>
              <p>{claim}</p>
            </div>
          ) : null}
        </header>
        <section className="current-answer" aria-live="polite">
          <p className="answer-text" key={active?.id}>{active?.answer ?? "No finding is available at this point."}</p>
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
          <section className="answer-history" aria-labelledby="finding-history">
            <h2 id="finding-history">How the finding changed</h2>
            <ol>
              {answers.slice(0, -1).reverse().map((beat) => (
                <li key={beat.id}>
                  <button type="button" className="history-link" onClick={() => seek(beat.at)}>
                    <span>{beat.answer}</span>
                    <span className="sr-only"> Jump to {fullDateLabel.format(beat.at)}</span>
                    <span aria-hidden="true">↗</span>
                  </button>
                </li>
              ))}
            </ol>
          </section>
        ) : null}
        {sidebar}
      </aside>

      <EvidencePanel playback={playback} event={activeEvent} focus={tracedSource} hovering={Boolean(hover)}
        nodes={visibleNodes} availableNodes={availableNodes} nodeIndex={nodeIndex} edges={visibleEdges}
        reaction={reaction} finding={data.finding} wordingPair={activeEvent ? data.wordingPairs?.[activeEvent.id] : undefined}
        trace={trace?.links}
        onCloseTrace={() => { setHoveredId(undefined); setSelectedId(undefined); }}
        onSelect={selectSource}
        onFollow={(link) => {
          const eligibleAt = story.edgeDates.get(link.edge.id) ?? link.node.at;
          if (link.later && eligibleAt !== null) controller.seek(eligibleAt);
          selectSource(link.node.id);
        }} />

      <section className="theatre" aria-label="Provenance graph and playback">
        <div className="theatre-header">
          <h2>Source timeline</h2>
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
              focused={graphFocus}
              trace={trace}
              signal={signal}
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
            {Object.entries(connectionStyle)
              .filter(([kind]) => story.edges.some((edge) => connectionKind(edge.kind) === kind))
              .map(([kind, style]) => (
                <span key={kind}><i className="legend-link" data-kind={kind} style={{ color: style.color }} />{style.label}</span>
              ))}
          </div>
        </div>
      </section>
    </main>
  );
}