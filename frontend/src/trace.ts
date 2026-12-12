import type { SourceNode, SourceRelationship } from "./playback-contract";

export interface TraceLink {
  edge: SourceRelationship;
  node: SourceNode;
  later: boolean;
}

export function traceAround(
  sourceId: string,
  edges: SourceRelationship[],
  nodes: ReadonlyMap<string, SourceNode>,
  edgeDates: ReadonlyMap<string, number>,
  cursor: number,
): TraceLink[] {
  return edges.flatMap((edge) => {
    const otherId = edge.fromId === sourceId ? edge.toId : edge.toId === sourceId ? edge.fromId : undefined;
    if (!otherId || otherId === sourceId) return [];
    const node = nodes.get(otherId);
    const edgeAt = edgeDates.get(edge.id);
    if (!node || node.at === null || edgeAt === undefined) return [];
    return [{ edge, node, later: Math.max(node.at, edgeAt) > cursor }];
  }).sort((a, b) => Number(a.later) - Number(b.later) || (a.node.at ?? 0) - (b.node.at ?? 0));
}
