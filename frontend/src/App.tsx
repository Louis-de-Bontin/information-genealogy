import { lazy, Suspense, useCallback, useMemo, useState, type FormEvent, type ReactNode } from "react";
import { cachedCases, findCachedCase, stageCase, type CachedCase } from "./cases";
import { EvidencePanel } from "./EvidencePanel";
import { connectionKind, connectionStyle, sourceStyle } from "./sourceStyle";
import { fullDateLabel, projectAtTime } from "./story";
import { majorEventLabel, PlaybackControls, TimelineControls } from "./TimelineControls";
import { traceAround } from "./trace";
import { useStoryController } from "./useStoryController";

const GraphCanvas = lazy(() => import("./GraphCanvas"));

export function App() {
  const [query, setQuery] = useState("");
  const [hint, setHint] = useState("");
  const [run, setRun] = useState<{ data: CachedCase; count: number; input?: string }>({ data: stageCase, count: 0 });

  function open(data: CachedCase, input?: string) {
    setQuery("");
    setHint("");
    setRun((current) => ({ data, input, count: current.count + 1 }));
  }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const input = query.trim();
    const next = input ? findCachedCase(input) : run.data;
    if (next) open(next, input ? query : run.input);
    else setHint("This build replays cached cases. Choose a cached investigation.");
  }

  return (
    <div className="app-shell">
      <header className="masthead">
        <div className="brand">
          <span className="brand-icon" aria-hidden="true"><i /><i /><i /></span>
          <span>Information <strong>Genealogy</strong></span>
        </div>
        <div className="cache-status"><i aria-hidden="true" /> Cached replay</div>
      </header>
      <Investigation key={run.count} data={run.data} input={run.input} autoPlay={run.count > 0} entry={
        <details className="entry">
          <summary>Load an investigation</summary>
          <form className="query-form" onSubmit={submit}>
            <label htmlFor="question" className="sr-only">Enter a claim or source URL</label>
            <input
              id="question"
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              placeholder="Paste a claim or source URL"
            />
            <button type="submit">Load replay <span aria-hidden="true">↗</span></button>
          </form>
          <div className="case-switch" aria-label="Cached cases">
            {cachedCases.map((item) => (
              <button key={item.id} type="button" aria-pressed={item.id === run.data.id} onClick={() => open(item)}>
                {item.label}
              </button>
            ))}
          </div>
          {hint ? <p role="status" className="query-hint">{hint}</p> : <p className="fixture-notice">{run.data.notice}</p>}
        </details>
      } />
    </div>
  );
}

function Investigation({ data, input, autoPlay, entry }: { data: CachedCase; input?: string; autoPlay: boolean; entry: ReactNode }) {
  const controller = useStoryController(data.revision, autoPlay);
  const { story, playback, cursor, pause } = controller;
  const [selectedId, setSelectedId] = useState<string>();
  const [hoveredId, setHoveredId] = useState<string>();
  const selection = useMemo(() => projectAtTime(story, playback.reaction, cursor), [story, playback.reaction, cursor]);
  const { answers, activeEvent, visibleNodes, visibleEdges, reaction, featured } = selection;
  const active = answers.at(-1);
  const availableNodes = [...visibleNodes, ...story.undatedNodes];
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
    setSelectedId(undefined);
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
          {story.hasTimeline ? <PlaybackControls playing={controller.playing} atEnd={controller.atEnd} onToggle={togglePlayback} /> : null}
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
        {entry}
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
              key={controller.revisionId}
              nodes={story.datedNodes}
              edges={story.edges}
              edgeDates={story.edgeDates}
              playing={controller.playing}
              start={story.start}
              end={story.end}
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
