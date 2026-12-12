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

function sortByAt(nodes: InvestigationPlayback["nodes"]) {
  return [...nodes].sort((a, b) => {
    if (a.at == null && b.at == null) return 0;
    if (a.at == null) return 1;
    if (b.at == null) return -1;
    return a.at - b.at;
  });
}

/**
 * Worker-shaped batches (findings §2.9): edges only when both endpoints exist;
 * milestones when all nodeIds (and edgeIds) are present; conclusion on the last frame.
 */
export function buildPublishBatchFrames(
  playback: InvestigationPlayback,
): PartialPlaybackFrame[] {
  const inv = playback.investigation;
  const researching = { ...inv, status: "researching" as const };
  const inputNode =
    playback.nodes.find((n) => n.url === inv.question) ??
    playback.nodes.find((n) => n.sourceType === "social") ??
    playback.nodes[0];

  const primary = sortByAt(
    playback.nodes.filter((n) => n.role === "primary_evidence"),
  );
  const reports = sortByAt(playback.nodes.filter((n) => n.role === "reports"));
  const repeats = sortByAt(playback.nodes.filter((n) => n.role === "repeats"));
  const clarifies = sortByAt(
    playback.nodes.filter((n) => n.role === "clarifies"),
  );

  const batches: InvestigationPlayback["nodes"][] = [];
  if (inputNode) {
    batches.push([inputNode]);
  }
  if (primary.length) {
    batches.push(primary);
  }
  if (reports.length) {
    batches.push(reports);
  }
  for (const node of repeats) {
    if (inputNode && node.id === inputNode.id) {
      continue;
    }
    batches.push([node]);
  }
  if (clarifies.length) {
    batches.push(clarifies);
  }

  const nodeIds = new Set<string>();
  const edgeIds = new Set<string>();
  const milestoneIds = new Set<string>();
  let accumulatedNodes: InvestigationPlayback["nodes"] = [];
  let accumulatedEdges: InvestigationPlayback["edges"] = [];
  let accumulatedMilestones: InvestigationPlayback["milestones"] = [];

  const frames: PartialPlaybackFrame[] = [
    { investigation: { ...inv, status: "queued" } },
  ];

  const syncGraph = () => {
    for (const edge of playback.edges) {
      if (
        nodeIds.has(edge.fromId) &&
        nodeIds.has(edge.toId) &&
        !edgeIds.has(edge.id)
      ) {
        accumulatedEdges.push(edge);
        edgeIds.add(edge.id);
      }
    }
    for (const milestone of playback.milestones) {
      if (milestoneIds.has(milestone.id)) {
        continue;
      }
      const nodesOk = milestone.nodeIds.every((id) => nodeIds.has(id));
      const edgesOk = milestone.edgeIds.every((id) => edgeIds.has(id));
      if (nodesOk && edgesOk) {
        accumulatedMilestones.push(milestone);
        milestoneIds.add(milestone.id);
      }
    }
  };

  for (const batch of batches) {
    for (const node of batch) {
      nodeIds.add(node.id);
    }
    accumulatedNodes = playback.nodes.filter((n) => nodeIds.has(n.id));
    syncGraph();
    frames.push({
      investigation: researching,
      nodes: structuredClone(accumulatedNodes),
      edges: structuredClone(accumulatedEdges),
      milestones: structuredClone(accumulatedMilestones),
      reaction: { status: "pending", buckets: [] },
      conclusion: null,
    });
  }

  frames.push({
    investigation: researching,
    nodes: playback.nodes,
    edges: playback.edges,
    milestones: playback.milestones,
    reaction: emptyReaction,
    conclusion: null,
  });

  frames.push({
    investigation: { ...inv, status: "ready" },
    nodes: playback.nodes,
    edges: playback.edges,
    milestones: playback.milestones,
    reaction: playback.reaction,
    conclusion: playback.conclusion,
  });

  return frames;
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