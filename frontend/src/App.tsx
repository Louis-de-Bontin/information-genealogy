import { lazy, Suspense, useCallback, useMemo, useState, type FormEvent, type ReactNode } from "react";
import { cachedCases, findCachedCase, stageCase, type CachedCase } from "./cases";
import { EvidencePanel } from "./EvidencePanel";
import { connectionStyle, sourceStyle } from "./sourceStyle";
import { dateLabel, fullDateLabel, projectAtTime } from "./story";
import { PlaybackControls, TimelineControls } from "./TimelineControls";
import { useStoryController } from "./useStoryController";

const GraphCanvas = lazy(() => import("./GraphCanvas"));

export function App() {
  const [query, setQuery] = useState("");
  const [hint, setHint] = useState("");
  const [run, setRun] = useState({ data: stageCase, count: 0 });

  function open(data: CachedCase) {
    setQuery("");
    setHint("");
    setRun((current) => ({ data, count: current.count + 1 }));
  }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const next = query.trim() ? findCachedCase(query) : run.data;
    if (next) open(next);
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
      <Investigation key={run.count} data={run.data} autoPlay={run.count > 0} entry={
        <div className="entry">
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
        </div>
      } />
    </div>
  );
}

function Investigation({ data, autoPlay, entry }: { data: CachedCase; autoPlay: boolean; entry: ReactNode }) {
  const controller = useStoryController(data.revision, autoPlay);
  const { story, playback, cursor, pause } = controller;
  const [selectedId, setSelectedId] = useState<string>();
  const [hoveredId, setHoveredId] = useState<string>();
  const selection = useMemo(() => projectAtTime(story, playback.reaction, cursor), [story, playback.reaction, cursor]);
  const { answers, activeEvent, visibleNodes, visibleEdges, reaction, featured } = selection;
  const active = answers.at(-1);
  const availableNodes = [...visibleNodes, ...story.undatedNodes];
  const nodeIndex = useMemo(() => new Map(playback.nodes.map((node) => [node.id, node])), [playback.nodes]);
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
    setSelectedId(undefined);
    controller.toggle();
  }

  return (
    <main className="investigation">
      <aside className="narrative" aria-label="Question and answer history">
        {entry}
        <div className="question">
          <p className="kicker">Investigation</p>
          <h1>{data.id === "mario" ? "How did the reported briefings become a viral claim?" : playback.investigation.question}</h1>
          {data.id === "mario" ? (
            <a className="source-link question-link" href={data.revision.playback.investigation.question}
              target="_blank" rel="noreferrer">Open the input post ↗</a>
          ) : null}
        </div>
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
          {story.hasTimeline ? <PlaybackControls playing={controller.playing} atEnd={controller.atEnd} onToggle={togglePlayback} /> : null}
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
              key={controller.revisionId}
              nodes={story.datedNodes}
              edges={story.edges}
              edgeDates={story.edgeDates}
              playing={controller.playing}
              start={story.start}
              end={story.end}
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
