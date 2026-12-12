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

/** Eight batches for timed reveal without Convex. */
export const demoClaimFrames: PartialPlaybackFrame[] = [
  {
    investigation: {
      id: demoClaimPlayback.investigation.id,
      question: demoClaimPlayback.investigation.question,
      claim: demoClaimPlayback.investigation.claim,
      status: "queued",
    },
  },
  {
    investigation: {
      ...demoClaimPlayback.investigation,
      status: "researching",
    },
    nodes: [demoClaimPlayback.nodes[0]!],
    milestones: [demoClaimPlayback.milestones[0]!],
    reaction: { status: "pending", buckets: [] },
  },
  {
    investigation: {
      ...demoClaimPlayback.investigation,
      status: "researching",
    },
    nodes: demoClaimPlayback.nodes.slice(0, 3),
    edges: demoClaimPlayback.edges.slice(0, 2),
    milestones: [demoClaimPlayback.milestones[0]!],
  },
  {
    investigation: {
      ...demoClaimPlayback.investigation,
      status: "researching",
    },
    nodes: demoClaimPlayback.nodes.slice(0, 6),
    edges: demoClaimPlayback.edges.slice(0, 4),
    milestones: [demoClaimPlayback.milestones[0]!],
  },
  {
    investigation: {
      ...demoClaimPlayback.investigation,
      status: "researching",
    },
    nodes: demoClaimPlayback.nodes.slice(0, 8),
    edges: demoClaimPlayback.edges.slice(0, 7),
    milestones: [demoClaimPlayback.milestones[0]!, demoClaimPlayback.milestones[2]!],
  },
  {
    investigation: {
      ...demoClaimPlayback.investigation,
      status: "researching",
    },
    nodes: demoClaimPlayback.nodes.slice(0, 9),
    edges: demoClaimPlayback.edges.slice(0, 8),
    milestones: demoClaimPlayback.milestones.slice(0, 3),
  },
  {
    investigation: {
      ...demoClaimPlayback.investigation,
      status: "researching",
    },
    nodes: demoClaimPlayback.nodes,
    edges: demoClaimPlayback.edges,
    milestones: demoClaimPlayback.milestones,
    reaction: emptyReaction,
  },
  {
    investigation: {
      ...demoClaimPlayback.investigation,
      status: "ready",
    },
    nodes: demoClaimPlayback.nodes,
    edges: demoClaimPlayback.edges,
    milestones: demoClaimPlayback.milestones,
    reaction: demoClaimPlayback.reaction,
    conclusion: demoClaimPlayback.conclusion,
  },
];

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