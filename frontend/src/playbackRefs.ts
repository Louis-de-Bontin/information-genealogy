import type { InvestigationPlayback } from "./playback-contract";

export function unresolvedPlaybackReferences(playback: InvestigationPlayback): string[] {
  const errors: string[] = [];
  const nodeIds = new Set(playback.nodes.map((n) => n.id));
  const edgeIds = new Set(playback.edges.map((e) => e.id));

  for (const edge of playback.edges) {
    if (!nodeIds.has(edge.fromId)) errors.push(`edge ${edge.id}: missing fromId`);
    if (!nodeIds.has(edge.toId)) errors.push(`edge ${edge.id}: missing toId`);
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

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null;
}

/** Boundary guard for InvestigationPlayback JSON (Exa mock handoff). */
export function acceptPlayback(value: unknown): value is InvestigationPlayback {
  if (!isRecord(value)) return false;
  const inv = value.investigation;
  if (!isRecord(inv) || typeof inv.id !== "string" || typeof inv.question !== "string") return false;
  if (!["queued", "researching", "ready", "failed"].includes(String(inv.status))) return false;
  if (inv.claim !== null && typeof inv.claim !== "string") return false;
  if (!Array.isArray(value.nodes) || !Array.isArray(value.edges) || !Array.isArray(value.milestones)) return false;
  if (!isRecord(value.reaction) || typeof value.reaction.status !== "string") return false;
  if (!Array.isArray(value.reaction.buckets)) return false;
  if (value.conclusion !== null && !isRecord(value.conclusion)) return false;
  return unresolvedPlaybackReferences(value as unknown as InvestigationPlayback).length === 0;
}