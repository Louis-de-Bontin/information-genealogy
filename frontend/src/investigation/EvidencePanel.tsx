import type { FeaturedFinding } from "./cases";
import type { InvestigationPlayback, ReactionBucket, SourceNode, SourceRelationship } from "../types/playback";
import { relationshipLabel, sourceStyle } from "../graph/sourceStyle";
import type { TraceLink } from "./trace";

interface Props {
  playback: InvestigationPlayback;
  event?: { id: string; at: number; title: string; detail: string; kind: string; nodeIds: string[] };
  focus?: SourceNode;
  hovering: boolean;
  nodes: SourceNode[];
  availableNodes: SourceNode[];
  nodeIndex: Map<string, SourceNode>;
  edges: SourceRelationship[];
  reaction?: ReactionBucket;
  finding?: FeaturedFinding;
  wordingPair?: readonly [string, string];
  trace?: TraceLink[];
  onSelect: (id: string) => void;
  onFollow: (link: TraceLink) => void;
  onCloseTrace: () => void;
}

const eventLabels: Record<string, string> = {
  earliest_observed: "Earliest observed", wording_changed: "Wording changed",
  spread: "Coverage", official_response: "Official response", correction: "Correction",
  retraction: "Retraction",
};

export function EvidencePanel({ playback, event, focus, hovering, nodes, availableNodes, nodeIndex, edges, reaction, finding, wordingPair, trace, onSelect, onFollow, onCloseTrace }: Props) {
  const comparison = event && getComparison(event, playback, nodes, edges, nodeIndex, wordingPair);
  const relevantEdges = edges.filter((edge) => edge.fromId === focus?.id || edge.toId === focus?.id);
  const showSource = trace !== undefined && focus;
  const showingFinding = event?.kind === "finding";
  const eventSources = event?.nodeIds.flatMap((id) => {
    const node = nodeIndex.get(id);
    return node ? [node] : [];
  }) ?? [];
  const retractionIds = new Set(edges.filter((edge) => edge.kind === "retracts").map((edge) => edge.fromId));
  const retractions = nodes.filter((node) => node.role === "retracts" || retractionIds.has(node.id));
  return (
    <aside className="evidence" aria-label="Timeline evidence and reaction">
      {trace && showSource ? (
        <>
          <section className="claim-hero" aria-label="Source wording">
            <div className="hero-label">
              <p className="kicker">{showSource.publisher}</p>
              {!hovering ? <button type="button" className="text-button" onClick={onCloseTrace}>Clear focus</button> : null}
            </div>
            <h2 key={showSource.id}>{showSource.excerpt.trim() || showSource.title}</h2>
          </section>
          <section className="trace-list" aria-label="Connected sources">
            <TraceGroup label="Earlier or same date" links={trace.filter(({ node }) => (node.at ?? 0) <= (showSource.at ?? 0))} hovering={hovering} onFollow={onFollow} />
            <TraceGroup label="Later connections" links={trace.filter(({ node }) => (node.at ?? 0) > (showSource.at ?? 0))} hovering={hovering} onFollow={onFollow} />
            {!trace.length ? <p className="muted">No direct links were recorded for this source.</p> : null}
            {hovering ? <p className="hero-context">Click the star to keep this trace open.</p> : null}
          </section>
          {!hovering ? <SourceDetail node={showSource} edges={relevantEdges} nodeIndex={nodeIndex} /> : null}
        </>
      ) : showingFinding ? (
        <section className="evidence-event outcome" aria-label="Evidence behind the finding">
          <h2>{finding?.heading ?? "Evidence behind the finding"}</h2>
          {finding ? <p>{finding.detail}</p> : null}
          {finding ? finding.sources.map(({ id, quote }) => {
            const node = eventSources.find((source) => source.id === id);
            return node ? <EvidenceExcerpt key={id} node={node} quote={quote} onSelect={onSelect} /> : null;
          }) : eventSources.slice(0, 2).map((node) => <EvidenceExcerpt key={node.id} node={node} onSelect={onSelect} />)}
          <div className="retraction-note" data-recorded={retractions.length > 0}>
            {retractions.length ? retractions.map((node) => (
              <div key={node.id}>
                <h3>Retraction by {node.publisher}</h3>
                <EvidenceExcerpt node={node} onSelect={onSelect} />
              </div>
            )) : <p>No retraction of the claim found in the retrieved sources.</p>}
          </div>
          {nodes.filter((node) => node.role === "corrects").map((node) => (
            <EvidenceExcerpt key={node.id} node={node} onSelect={onSelect} />
          ))}
        </section>
      ) : event ? (
        <section key={event.id} className="evidence-event" data-event={event.kind} aria-label="Current event">
          <p className="kicker">{eventLabels[event.kind]}</p>
          <h2>{event.title}</h2>
          {event.detail ? <p>{event.detail}</p> : null}
          {comparison ? (
            <div className="wording-pair" aria-label="Compare the wording">
              {comparison.map((node, index) => (
                <div key={node.id}>
                  <p className="kicker">{index === 0 ? "Earlier wording" : event.kind === "retraction" ? "Retraction" : "Later wording"}</p>
                  <EvidenceExcerpt node={node} onSelect={onSelect} />
                </div>
              ))}
            </div>
          ) : eventSources.slice(0, 1).map((node) => <EvidenceExcerpt key={node.id} node={node} onSelect={onSelect} />)}
        </section>
      ) : null}
      {availableNodes.length ? <details className="source-list">
        <summary>Browse sources <span>{availableNodes.length}</span></summary>
        {availableNodes.map((node) => (
          <button key={node.id} type="button" aria-pressed={node.id === focus?.id} onClick={() => onSelect(node.id)}>
            <span>{node.publisher}</span>
            <small>{node.at === null ? "Undated" : node.title}</small>
          </button>
        ))}
      </details> : null}
      {reaction ? <ReactionChart bucket={reaction} /> : null}
    </aside>
  );
}

function EvidenceExcerpt({ node, quote, onSelect }: { node: SourceNode; quote?: string; onSelect: Props["onSelect"] }) {
  const link = externalSource(node.snapshotUrl) ?? externalSource(node.url);
  return (
    <article className="evidence-excerpt">
      <button type="button" className="excerpt-publisher" onClick={() => onSelect(node.id)}>{node.publisher}</button>
      <blockquote>{quote ?? (node.excerpt.trim() || node.title)}</blockquote>
      {link ? <a className="source-link" href={link} target="_blank" rel="noreferrer">
        {node.snapshotUrl ? "Open republished excerpt" : "Open source"} <span aria-hidden="true">↗</span>
      </a> : null}
    </article>
  );
}

function TraceGroup({ label, links, hovering, onFollow }: {
  label: string; links: TraceLink[]; hovering: boolean; onFollow: (link: TraceLink) => void;
}) {
  if (!links.length) return null;
  return (
    <div className="trace-group">
      <h3>{label}</h3>
      <ul>
        {links.map(({ node, edge, later }) => {
          const name = <><strong>{node.publisher}</strong>{later ? <small>Preview</small> : null}</>;
          return (
            <li key={edge.id}>
              {hovering ? <span className="trace-source">{name}</span>
                : <button type="button" className="trace-source" onClick={() => onFollow({ node, edge, later })}>{name}</button>}
            </li>
          );
        })}
      </ul>
    </div>
  );
}

function getComparison(event: NonNullable<Props["event"]>, playback: InvestigationPlayback, nodes: SourceNode[], edges: SourceRelationship[], index: Map<string, SourceNode>, wordingPair?: readonly [string, string]) {
  if (!["wording_changed", "correction", "retraction"].includes(event.kind)) return;
  if (wordingPair) {
    const [earlier, later] = wordingPair.map((id) => nodes.find((node) => node.id === id));
    if (earlier && later) return [earlier, later];
  }
  const milestone = playback.milestones.find((item) => item.id === event.id);
  const related = edges.filter((edge) => milestone?.edgeIds.includes(edge.id));
  const revision = related.find((item) => item.kind === "corrects" || item.kind === "retracts");
  const candidates = nodes.filter((node) => event.nodeIds.includes(node.id));
  const edge = revision ?? related.find((item) => item.fromId === candidates[0]?.id && item.kind !== "quotes");
  const earlier = edge ? index.get(edge.toId) : candidates.at(-1);
  const later = edge ? index.get(edge.fromId) : candidates[0];
  if (earlier && later && earlier.id !== later.id) return [earlier, later];
}

function externalSource(url: string | undefined) {
  if (!url) return;
  try {
    const parsed = new URL(url);
    if (parsed.protocol === "https:" && !parsed.hostname.endsWith(".example")) return parsed.href;
  } catch {
    return;
  }
}

function SourceDetail({ node, edges, nodeIndex }: {
  node: SourceNode;
  edges: SourceRelationship[];
  nodeIndex: Map<string, SourceNode>;
}) {
  const style = sourceStyle[node.sourceType];
  const archive = externalSource(node.snapshotUrl);
  const link = archive ?? externalSource(node.url);
  return (
    <div className="source-detail">
      <div className="source-meta">
        <span><i style={{ backgroundColor: style.color }} />{style.label}</span>
      </div>
      <h3>{node.publisher}</h3>
      <p className="source-title">{node.title}</p>
      <blockquote>{node.excerpt}</blockquote>
      {link ? (
        <a className="source-link" href={link} target="_blank" rel="noreferrer">
          {archive ? "Open excerpt source" : "Open source"} <span aria-hidden="true">↗</span>
        </a>
      ) : null}
      {edges.length ? (
        <div className="related">
          {edges.map((edge) => {
            const fromPublisher = nodeIndex.get(edge.fromId)?.publisher;
            const toPublisher = nodeIndex.get(edge.toId)?.publisher;
            const evidenceUrl = externalSource(edge.evidence.url);
            return (
              <details key={edge.id}>
                <summary>{fromPublisher} · <span>{relationshipLabel[edge.kind]}</span> · {toPublisher}</summary>
                <p>{edge.evidence.reason}</p>
                {edge.evidence.quote ? <blockquote>{edge.evidence.quote}</blockquote> : null}
                {evidenceUrl ? (
                  <a className="source-link" href={evidenceUrl} target="_blank" rel="noreferrer">Open relationship evidence ↗</a>
                ) : null}
              </details>
            );
          })}
        </div>
      ) : null}
    </div>
  );
}

function ReactionChart({ bucket }: { bucket: ReactionBucket }) {
  const rows = bucket.kind === "poll"
    ? bucket.responses.map(({ label, percent }) => ({ label, value: percent + "%", width: percent }))
    : [
        { label: "Repeats claim", count: bucket.counts.repeatsClaim },
        { label: "Questions claim", count: bucket.counts.questionsClaim },
        { label: "Shares correction", count: bucket.counts.sharesCorrection },
        { label: "Other", count: bucket.counts.other },
      ].map(({ label, count }) => ({
        label,
        value: String(count),
        width: bucket.sampleSize > 0 ? count / bucket.sampleSize * 100 : 0,
      }));
  return (
    <section className="reaction" aria-label="Public reaction">
      <h2 className="kicker">{bucket.kind === "poll" ? "Published poll" : "Observed X posts"}</h2>
      {bucket.sampleSize === null ? null : <p className="reaction-period">Sample size {bucket.sampleSize}</p>}
      {bucket.kind === "poll" ? (
        <>
          <p className="poll-question">{bucket.question}</p>
          <p className="muted">{bucket.population}</p>
          {externalSource(bucket.sourceUrl) ? <a className="source-link" href={externalSource(bucket.sourceUrl)} target="_blank" rel="noreferrer">Open poll ↗</a> : null}
        </>
      ) : (
        <details className="sample-method"><summary>How the sample was collected</summary><p className="muted">{bucket.method}</p></details>
      )}
      {rows.map((row) => (
        <div className="chart-row" key={row.label}>
          <span>{row.label}</span><b>{row.value}</b>
          <div className="chart-track" aria-hidden="true"><i style={{ width: Math.min(100, Math.max(0, row.width)) + "%" }} /></div>
        </div>
      ))}
    </section>
  );
}
