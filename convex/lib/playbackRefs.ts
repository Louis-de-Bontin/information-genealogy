import type { Infer } from "convex/values";
import { investigationPlaybackValidator } from "../../contracts/playback-validators";

type Playback = Infer<typeof investigationPlaybackValidator>;

export function unresolvedPlaybackReferences(playback: Playback): string[] {
  const errors: string[] = [];
  const nodeIds = new Set(playback.nodes.map((n) => n.id));
  const edgeIds = new Set(playback.edges.map((e) => e.id));

  for (const edge of playback.edges) {
    if (!nodeIds.has(edge.fromId)) errors.push(`edge ${edge.id}: missing fromId ${edge.fromId}`);
    if (!nodeIds.has(edge.toId)) errors.push(`edge ${edge.id}: missing toId ${edge.toId}`);
  }
  for (const milestone of playback.milestones) {
    for (const id of milestone.nodeIds) {
      if (!nodeIds.has(id)) errors.push(`milestone ${milestone.id}: missing node ${id}`);
    }
    for (const id of milestone.edgeIds) {
      if (!edgeIds.has(id)) errors.push(`milestone ${milestone.id}: missing edge ${id}`);
    }
  }
  if (playback.conclusion) {
    for (const id of playback.conclusion.evidenceNodeIds) {
      if (!nodeIds.has(id)) errors.push(`conclusion cites missing node ${id}`);
    }
  }
  return errors;
}