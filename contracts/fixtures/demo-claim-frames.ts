import type { InvestigationPlayback } from "../playback-contract";
import { demoClaimPlayback } from "./demo-claim";

export type PartialPlaybackFrame = Partial<
  Omit<InvestigationPlayback, "investigation">
> & {
  investigation: InvestigationPlayback["investigation"];
};

const emptyReaction: InvestigationPlayback["reaction"] = {
  status: "unavailable",
  buckets: [],
};

export function applyPlaybackFrame(
  current: InvestigationPlayback,
  patch: PartialPlaybackFrame,
): InvestigationPlayback {
  return {
    investigation: patch.investigation,
    nodes: patch.nodes ?? current.nodes,
    edges: patch.edges ?? current.edges,
    milestones: patch.milestones ?? current.milestones,
    reaction: patch.reaction ?? current.reaction,
    conclusion:
      patch.conclusion !== undefined ? patch.conclusion : current.conclusion,
  };
}

export function materializeFrames(
  partials: PartialPlaybackFrame[],
): InvestigationPlayback[] {
  const seed: InvestigationPlayback = {
    investigation: partials[0]!.investigation,
    nodes: [],
    edges: [],
    milestones: [],
    reaction: { status: "pending", buckets: [] },
    conclusion: null,
  };
  const out: InvestigationPlayback[] = [];
  let current = seed;
  for (const patch of partials) {
    current = applyPlaybackFrame(current, patch);
    out.push(structuredClone(current));
  }
  return out;
}

function takeRatio<T>(items: T[], ratio: number, min = 0): T[] {
  if (items.length === 0) {
    return [];
  }
  const count = Math.min(
    items.length,
    Math.max(min, Math.ceil(items.length * ratio)),
  );
  return items.slice(0, count);
}

/** Eight batches for timed reveal without Convex (same pacing for any claim playback). */
export function buildDemoClaimRevealFrames(
  playback: InvestigationPlayback,
): PartialPlaybackFrame[] {
  const inv = playback.investigation;
  const { nodes, edges, milestones, reaction, conclusion } = playback;
  const researching = { ...inv, status: "researching" as const };
  const milestonePair =
    milestones.length >= 3
      ? [milestones[0]!, milestones[2]!]
      : milestones.slice(0, Math.min(2, milestones.length));

  return [
    {
      investigation: { ...inv, status: "queued" },
    },
    {
      investigation: researching,
      nodes: takeRatio(nodes, 0.1, 1),
      milestones: milestones.slice(0, 1),
      reaction: { status: "pending", buckets: [] },
    },
    {
      investigation: researching,
      nodes: takeRatio(nodes, 0.3, 1),
      edges: takeRatio(edges, 0.22, edges.length > 0 ? 1 : 0),
      milestones: milestones.slice(0, 1),
    },
    {
      investigation: researching,
      nodes: takeRatio(nodes, 0.6, 1),
      edges: takeRatio(edges, 0.44, edges.length > 0 ? 1 : 0),
      milestones: milestones.slice(0, 1),
    },
    {
      investigation: researching,
      nodes: takeRatio(nodes, 0.8, 1),
      edges: takeRatio(edges, 0.78, edges.length > 0 ? 1 : 0),
      milestones: milestonePair,
    },
    {
      investigation: researching,
      nodes: takeRatio(nodes, 0.9, 1),
      edges: takeRatio(edges, 0.89, edges.length > 0 ? 1 : 0),
      milestones: milestones.slice(0, Math.min(3, milestones.length)),
    },
    {
      investigation: researching,
      nodes,
      edges,
      milestones,
      reaction: emptyReaction,
    },
    {
      investigation: { ...inv, status: "ready" },
      nodes,
      edges,
      milestones,
      reaction,
      conclusion,
    },
  ];
}

export const demoClaimFrames = buildDemoClaimRevealFrames(demoClaimPlayback);

export const demoClaimMaterializedFrames = materializeFrames(demoClaimFrames);

/** Drive a local replay loop; returns a cancel function. */
export function replayFrames(
  frames: InvestigationPlayback[],
  intervalMs: number,
  onFrame: (frame: InvestigationPlayback, index: number) => void,
): () => void {
  if (frames.length === 0) {
    return () => {};
  }
  let index = 0;
  onFrame(frames[0]!, index);
  if (frames.length === 1) {
    return () => {};
  }
  const timer = setInterval(() => {
    index += 1;
    if (index >= frames.length) {
      clearInterval(timer);
      return;
    }
    onFrame(frames[index]!, index);
  }, intervalMs);
  return () => clearInterval(timer);
}