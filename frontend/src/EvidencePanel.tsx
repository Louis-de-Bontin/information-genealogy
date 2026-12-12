import type { InvestigationPlayback, ReactionBucket, SourceNode, SourceRelationship } from "./playback-contract";
import { relationshipLabel, sourceStyle } from "./sourceStyle";
import { dateLabel, fullDateLabel } from "./story";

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
  wordingPair?: readonly [string, string];
  onSelect: (id: string) => void;
}

const eventLabels: Record<string, string> = {
  earliest_observed: "Earliest observed", wording_changed: "Wording changed",
  spread: "Coverage", official_response: "Official response", correction: "Correction",
  retraction: "Retraction", finding: "Final finding",
};

export function EvidencePanel({ playback, event, focus, hovering, nodes, availableNodes, nodeIndex, edges, reaction, wordingPair, onSelect }: Props) {
  const comparison = event && getComparison(event, playback, nodes, edges, nodeIndex, wordingPair);
  const relevantEdges = edges.filter((edge) => edge.fromId === focus?.id || edge.toId === focus?.id);
  return (
    <aside className="evidence" aria-label="Timeline evidence and reaction">
      <div className="evidence-header">
        <p className="kicker">At this point</p>
        <h2>Evidence &amp; reaction</h2>
      </div>
      {hovering && focus ? (
        <section key={focus.id} className="evidence-event hover-note" aria-label="Source preview">
          <p className="kicker">Source preview</p>
          <h3>{focus.publisher}</h3>
          <p>{focus.excerpt || focus.title}</p>
        </section>
      ) : event ? (
        <section key={event.at} className="evidence-event" aria-label="Current event">
          <p className="kicker">{eventLabels[event.kind]} · <time>{fullDateLabel.format(event.at)}</time></p>
          <h3>{event.title === "Finding" ? "What the retrieved sources show" : event.title}</h3>
          {event.detail ? <p>{event.detail}</p> : null}
          {comparison ? (
            <div className="wording-pair">
              {comparison.map((node, index) => (
                <div key={node.id}>
                  <p className="kicker">{index === 0 ? "Earlier wording" : "Later wording"}</p>
                  <span>{node.publisher}</span>
                  <blockquote>{node.excerpt}</blockquote>
                  <button type="button" onClick={() => onSelect(node.id)}>Inspect source</button>
                </div>
              ))}
            </div>
          ) : null}
          {event.kind === "finding" && playback.conclusion?.unresolved.length ? (
            <details className="finding-limits">
              <summary>What remains unresolved</summary>
              <ul>{playback.conclusion.unresolved.map((item) => <li key={item}>{item}</li>)}</ul>
            </details>
          ) : null}
        </section>
      ) : null}
      {focus && !hovering ? <SourceDetail node={focus} edges={relevantEdges} nodeIndex={nodeIndex} /> : null}
      <details className="source-list">
        <summary>Available sources <span>{availableNodes.length}</span></summary>
        {availableNodes.map((node) => (
          <button key={node.id} type="button" aria-pressed={node.id === focus?.id} onClick={() => onSelect(node.id)}>
            <span>{node.publisher}</span>
            <small>{node.at === null ? "Undated" : dateLabel.format(node.at)}</small>
          </button>
        ))}
      </details>
      {playback.reaction.status === "unavailable" && !reaction
        ? <CoverageChart nodes={nodes} />
        : <ReactionChart bucket={reaction} />}
    </aside>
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

function CoverageChart({ nodes }: { nodes: SourceNode[] }) {
  const unique = [...new Map([...nodes].reverse().map((node) => [node.url, node])).values()];
  const rows = [
    { label: "Original or separate reporting", count: unique.filter((node) => node.role === "primary_evidence" || node.role === "reports").length },
    { label: "Repeats and relays", count: unique.filter((node) => node.role === "repeats").length },
    { label: "Responses and updates", count: unique.filter((node) => ["clarifies", "corrects", "retracts"].includes(node.role)).length },
  ];
  return (
    <section className="reaction" aria-label="Coverage in retrieved sources">
      <h2 className="kicker">Retrieved coverage</h2>
      <p className="reaction-period">{unique.length} dated {unique.length === 1 ? "source" : "sources"} at this point</p>
      {rows.map(({ label, count }) => (
        <div key={label} className="chart-row">
          <span>{label}</span><b>{count}</b>
          <div className="chart-track" aria-hidden="true"><i style={{ width: (unique.length ? count / unique.length * 100 : 0) + "%" }} /></div>
        </div>
      ))}
    </section>
  );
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
        <time>{node.at === null ? "Undated" : dateLabel.format(node.at)}</time>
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

function ReactionChart({ bucket }: { bucket?: ReactionBucket }) {
  const rows = !bucket ? [] : bucket.kind === "poll"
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
      <h2 className="kicker">{bucket?.kind === "poll" ? "Published poll" : "Observed X posts"}</h2>
      {bucket ? (
        <>
          <p className="reaction-period">
            {dateLabel.format(bucket.startAt)}–{dateLabel.format(bucket.endAt)}
            {bucket.sampleSize === null ? null : " · n = " + bucket.sampleSize}
          </p>
          {bucket.kind === "poll" ? (
            <><p className="poll-question">{bucket.question}</p><p className="muted">{bucket.population}</p>
            {externalSource(bucket.sourceUrl) ? <a className="source-link" href={externalSource(bucket.sourceUrl)} target="_blank" rel="noreferrer">Open poll ↗</a> : null}</>
          ) : (
            <details className="sample-method"><summary>How the sample was collected</summary><p className="muted">{bucket.method}</p></details>
          )}
          {rows.map((row) => (
            <div className="chart-row" key={row.label}>
              <span>{row.label}</span><b>{row.value}</b>
              <div className="chart-track" aria-hidden="true"><i style={{ width: Math.min(100, Math.max(0, row.width)) + "%" }} /></div>
            </div>
          ))}
        </>
      ) : (
        <p className="muted">No completed sample at this date.</p>
      )}
    </section>
  );
}
