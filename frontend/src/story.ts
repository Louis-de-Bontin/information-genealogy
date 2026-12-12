import type { InvestigationPlayback, ReactionBucket, SourceNode, SourceRelationship, TimelineMilestone, Timestamp } from "./playback-contract";

export interface PlaybackRevision {
  id: string;
  playback: InvestigationPlayback;
  answers?: Readonly<Record<string, string>>;
  documentedAt?: Readonly<Record<string, Timestamp>>;
}

export interface StoryAnswer {
  id: string;
  at: Timestamp;
  title: string;
  detail: string;
  answer: string;
  nodeIds: string[];
}

interface Beat {
  id: string;
  at: Timestamp;
  title: string;
  detail: string;
  kind: TimelineMilestone["kind"] | "finding";
  nodeIds: string[];
  answer?: StoryAnswer;
}

interface Segment {
  from: Timestamp;
  to: Timestamp;
  start: number;
  end: number;
}

export interface Story {
  start: Timestamp;
  end: Timestamp;
  duration: number;
  hasTimeline: boolean;
  beats: Beat[];
  segments: Segment[];
  datedNodes: SourceNode[];
  undatedNodes: SourceNode[];
  edges: SourceRelationship[];
  edgeDates: ReadonlyMap<string, Timestamp>;
}

const editorialPriority = {
  earliest_observed: 1,
  spread: 2,
  wording_changed: 3,
  official_response: 4,
  correction: 5,
  retraction: 6,
  finding: 7,
};

function historicalDate(node: SourceNode) {
  if (node.at === null || !Number.isFinite(node.at)) return null;
  if (node.dateBasis === "archived" && node.snapshotAt !== undefined && Number.isFinite(node.snapshotAt)) {
    return Math.max(node.at, node.snapshotAt);
  }
  return node.at;
}

export function compileStory({ playback, answers, documentedAt }: PlaybackRevision): Story {
  const dates = new Map<string, Timestamp>();
  const datedNodes: SourceNode[] = [];
  const undatedNodes: SourceNode[] = [];
  for (const node of playback.nodes) {
    const at = historicalDate(node);
    if (at === null) undatedNodes.push({ ...node, at: null });
    else {
      dates.set(node.id, at);
      datedNodes.push(at === node.at ? node : { ...node, at });
    }
  }
  datedNodes.sort((left, right) => (left.at ?? 0) - (right.at ?? 0) || left.id.localeCompare(right.id));

  const edgeDates = new Map<string, Timestamp>();
  const edges = playback.edges.filter((edge) => {
    const from = dates.get(edge.fromId);
    const to = dates.get(edge.toId);
    const documented = documentedAt?.[edge.id];
    if (from === undefined || to === undefined || (documented !== undefined && !Number.isFinite(documented))) return false;
    edgeDates.set(edge.id, Math.max(from, to, documented ?? -Infinity));
    return true;
  });

  const eligible = (ids: string[], at: Timestamp, dateIndex: ReadonlyMap<string, Timestamp>) =>
    ids.every((id) => (dateIndex.get(id) ?? Infinity) <= at);
  const events: Beat[] = [];
  for (const milestone of playback.milestones) {
    if (!Number.isFinite(milestone.at) || !milestone.nodeIds.length
      || !eligible(milestone.nodeIds, milestone.at, dates)
      || !eligible(milestone.edgeIds, milestone.at, edgeDates)) continue;
    const answer = answers?.[milestone.id]?.trim();
    events.push({
      ...milestone,
      answer: answer ? { ...milestone, answer } : undefined,
    });
  }

  const earliest = datedNodes[0];
  const start = earliest?.at ?? 0;
  if (earliest && !events.some((event) => event.at === start && event.answer)) {
    const opening = {
      id: "opening",
      at: start,
      title: "Earliest source found",
      detail: earliest.title,
      nodeIds: [earliest.id],
    };
    events.push({
      ...opening,
      kind: "earliest_observed",
      answer: { ...opening, answer: earliest.publisher + " reported: “" + earliest.excerpt + "”" },
    });
  }

  const { conclusion } = playback;
  if (conclusion && Number.isFinite(conclusion.asOf) && conclusion.evidenceNodeIds.length
    && eligible(conclusion.evidenceNodeIds, conclusion.asOf, dates)) {
    const finding = {
      id: "conclusion",
      at: conclusion.asOf,
      title: "Finding",
      detail: "",
      nodeIds: conclusion.evidenceNodeIds,
    };
    events.push({
      ...finding,
      kind: "finding",
      answer: { ...finding, answer: answers?.[finding.id]?.trim() || conclusion.summary },
    });
  }

  // One chapter per timestamp. The highest-priority event leads, while all eligible sources stay highlighted.
  events.sort((left, right) => left.at - right.at
    || editorialPriority[right.kind] - editorialPriority[left.kind]
    || left.id.localeCompare(right.id));
  const byDate = new Map<Timestamp, Beat>();
  for (const event of events) {
    const existing = byDate.get(event.at);
    if (!existing) {
      byDate.set(event.at, event);
      continue;
    }
    byDate.set(event.at, {
      ...existing,
      nodeIds: [...new Set([...existing.nodeIds, ...event.nodeIds])],
      answer: existing.answer ?? event.answer,
    });
  }

  const beats = [...byDate.values()];
  const end = Math.max(start, datedNodes.at(-1)?.at ?? start, beats.at(-1)?.at ?? start);
  const stops = [...new Set([start, ...beats.map((beat) => beat.at), end])];
  const segments: Segment[] = [];
  let elapsed = 0;
  let previous = start;
  for (const at of stops) {
    if (at !== previous) {
      segments.push({ from: previous, to: at, start: elapsed, end: elapsed + 4_000 });
      elapsed += 4_000;
    }
    const hold = at === end ? 7_000 : 8_000;
    segments.push({ from: at, to: at, start: elapsed, end: elapsed + hold });
    elapsed += hold;
    previous = at;
  }
  return { start, end, duration: elapsed, hasTimeline: Boolean(earliest), beats, segments, datedNodes, undatedNodes, edges, edgeDates };
}

export function timeAt(story: Story, elapsed: number) {
  const segment = story.segments.find((candidate) => elapsed < candidate.end);
  if (!segment) return story.end;
  if (segment.from === segment.to) return segment.from;
  const position = (Math.max(elapsed, segment.start) - segment.start) / (segment.end - segment.start);
  return Math.min(segment.to - 1, Math.round(segment.from + (segment.to - segment.from) * position));
}

export function offsetAt(story: Story, timestamp: Timestamp) {
  const date = Math.max(story.start, Math.min(timestamp, story.end));
  for (const segment of story.segments) {
    if (date === segment.from) return segment.start;
    if (date > segment.from && date < segment.to) {
      const position = (date - segment.from) / (segment.to - segment.from);
      return segment.start + position * (segment.end - segment.start);
    }
  }
  return story.duration;
}

function reactionTime(bucket: ReactionBucket) {
  return bucket.kind === "poll" ? bucket.publishedAt : bucket.endAt;
}

export function countDownstreamPublishers(source: SourceNode, visibleNodes: SourceNode[], visibleEdges: SourceRelationship[]) {
  const publishersById = new Map(visibleNodes.map((node) => [node.id, node.publisher.trim().toLowerCase()]));
  const citingNodes = new Map<string, string[]>();
  for (const edge of visibleEdges) {
    if (edge.kind !== "cites" && edge.kind !== "quotes") continue;
    const sources = citingNodes.get(edge.toId) ?? [];
    sources.push(edge.fromId);
    citingNodes.set(edge.toId, sources);
  }
  const visited = new Set([source.id]);
  const queued = [source.id];
  const publishers = new Set<string>();
  while (queued.length) {
    const id = queued.pop();
    if (id === undefined) break;
    for (const citer of citingNodes.get(id) ?? []) {
      if (visited.has(citer)) continue;
      visited.add(citer);
      queued.push(citer);
      const publisher = publishersById.get(citer);
      if (publisher && publisher !== publishersById.get(source.id)) publishers.add(publisher);
    }
  }
  return publishers.size;
}

export function projectAtTime(story: Story, reaction: InvestigationPlayback["reaction"], cursor: Timestamp) {
  const history = story.beats.filter((beat) => beat.at <= cursor);
  const answers = history.flatMap((beat) => beat.answer ? [beat.answer] : []);
  const activeEvent = history.at(-1);
  const visibleNodes = story.datedNodes.filter((node) => node.at !== null && node.at <= cursor).reverse();
  const visibleEdges = story.edges.filter((edge) => (story.edgeDates.get(edge.id) ?? Infinity) <= cursor);
  const available = reaction.buckets.reduce<ReactionBucket | undefined>((latest, bucket) => {
    if (reactionTime(bucket) > cursor || !Number.isFinite(reactionTime(bucket))) return latest;
    return !latest || reactionTime(bucket) >= reactionTime(latest) ? bucket : latest;
  }, undefined);
  const candidates = visibleNodes.filter((node) => activeEvent?.nodeIds.includes(node.id));
  let featured = candidates[0] ?? visibleNodes[0];
  if (activeEvent?.kind === "spread") {
    let highest = 0;
    for (const node of candidates) {
      const count = countDownstreamPublishers(node, visibleNodes, visibleEdges);
      if (count > highest) {
        featured = node;
        highest = count;
      }
    }
  }
  return { answers, activeEvent, visibleNodes, visibleEdges, reaction: available, featured };
}

export const dateLabel = new Intl.DateTimeFormat("en", {
  month: "short",
  day: "numeric",
  timeZone: "UTC",
});

export const fullDateLabel = new Intl.DateTimeFormat("en", {
  month: "long",
  day: "numeric",
  year: "numeric",
  timeZone: "UTC",
});
