import { useEffect, useRef, useState } from "react";
import { createGraphScene } from "./graphScene";
import type { SourceNode, SourceRelationship } from "../types/playback";
import type { TraceLink } from "../investigation/trace";

interface GraphCanvasProps {
  nodes: SourceNode[];
  edges: SourceRelationship[];
  edgeDates: ReadonlyMap<string, number>;
  playing: boolean;
  start: number;
  end: number;
  cursor: number;
  focused: SourceNode | undefined;
  trace?: { sourceId: string; links: TraceLink[] };
  signal?: { id: string; nodeIds: string[] };
  onSelect: (id: string) => void;
  onHover: (id?: string) => void;
  onExplore: () => void;
}

export default function GraphCanvas({ nodes, edges, edgeDates, playing, start, end, cursor, focused, trace, signal, onSelect, onHover, onExplore }: GraphCanvasProps) {
  const host = useRef<HTMLDivElement>(null);
  const label = useRef<HTMLDivElement>(null);
  const scene = useRef<ReturnType<typeof createGraphScene> | null>(null);
  const latest = useRef({ cursor, focusedId: focused?.id, trace, signal, onSelect, onHover, onExplore });
  const [unavailable, setUnavailable] = useState(false);
  const [picks, setPicks] = useState<string[]>([]);
  const nearby = picks.flatMap((id) => {
    const node = nodes.find((item) => item.id === id);
    return node && node.at !== null && node.at <= cursor ? [node] : [];
  });

  useEffect(() => {
    latest.current = { cursor, focusedId: focused?.id, trace, signal, onSelect, onHover, onExplore };
  }, [cursor, focused, trace, signal, onSelect, onHover, onExplore]);

  useEffect(() => {
    if (!host.current || !label.current) return;
    try {
      scene.current = createGraphScene({
        host: host.current,
        label: label.current,
        getView: () => latest.current,
        onHover: (id) => latest.current.onHover(id),
        onPick: (ids) => {
          setPicks(ids.length > 1 ? ids : []);
          if (ids.length === 1) latest.current.onSelect(ids[0]);
        },
        onExplore: () => {
          setPicks([]);
          latest.current.onExplore();
        },
      });
      setUnavailable(false);
    } catch {
      setUnavailable(true);
    }
    return () => {
      scene.current?.dispose();
      scene.current = null;
    };
  }, []);

  useEffect(() => {
    scene.current?.sync(nodes, edges, edgeDates, start, end);
  }, [nodes, edges, edgeDates, start, end]);

  useEffect(() => {
    if (playing) scene.current?.returnToStory();
  }, [playing]);

  return (
    <div className="graph-stage" aria-label="Three-dimensional source timeline">
      <div className="graph-canvas" ref={host} aria-hidden="true" />
      <div className="graph-label" ref={label} aria-hidden="true" hidden>{focused?.publisher}</div>
      {unavailable ? (
        <div className="graph-fallback">3D is unavailable here. The timeline and source list are still interactive.</div>
      ) : (
        <>
          <button type="button" className="view-button" onClick={() => { setPicks([]); scene.current?.resetView(); }}>
            Reset view
          </button>
          <p className="orbit-help">{trace?.links.some((link) => link.later)
            ? "Faint stars preview sources beyond this date"
            : "Hover to trace · Click to pin · Drag to orbit"}</p>
        </>
      )}
      {nearby.length > 1 ? (
        <section className="star-picker" aria-label="Overlapping sources" onKeyDown={(event) => {
          if (event.key === "Escape") setPicks([]);
        }}>
          <div className="star-picker-header">
            <strong>{nearby.length} sources here</strong>
            <button type="button" onClick={() => setPicks([])}>Close</button>
          </div>
          <div className="star-picker-list">
            {nearby.map((node) => (
              <button key={node.id} type="button" onClick={() => { onSelect(node.id); setPicks([]); }}>
                <strong>{node.publisher}</strong>
                <span>{node.title}</span>
              </button>
            ))}
          </div>
        </section>
      ) : null}
    </div>
  );
}
