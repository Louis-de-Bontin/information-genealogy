import { lazy, Suspense, useCallback, useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { connectionKind, connectionStyle, sourceStyle } from "../graph/sourceStyle";
import type { CachedCase } from "./cases";
import { EvidencePanel } from "./EvidencePanel";
import { fullDateLabel, projectAtTime, type PlaybackRevision } from "./story";
import { majorEventLabel, PlaybackControls, TimelineControls } from "./TimelineControls";
import { traceAround } from "./trace";
import { useStoryController } from "./useStoryController";

const GraphCanvas = lazy(() => import("../graph/GraphCanvas"));

export function InvestigationShell({
  data,
  input,
  sidebar,
  revision,
  autoPlay,
  graphKey,
  bootstrapRevision,
  initialFocusNodeId,
  onLoadDemo,
}: {
  data: CachedCase;
  input?: string;
  sidebar: ReactNode;
  revision: PlaybackRevision;
  autoPlay: boolean;
  graphKey: string;
  bootstrapRevision?: PlaybackRevision;
  initialFocusNodeId?: string;
  onLoadDemo?: () => void;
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
  const failed = playback.investigation.status === "failed";

  useEffect(() => {
    if (!initialFocusNodeId || !ready) return;
    setSelectedId(initialFocusNodeId);
  }, [initialFocusNodeId, ready, revision.id]);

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
        {failed ? (
          <section className="investigation-failed" role="alert">
            <p className="kicker">Investigation failed</p>
            <p>{playback.investigation.error ?? "Something went wrong while researching this claim."}</p>
            {onLoadDemo ? (
              <button type="button" onClick={onLoadDemo}>
                Load cached demo replay
              </button>
            ) : null}
          </section>
        ) : null}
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
