import { useEffect, useMemo } from "react";
import { useQuery } from "convex/react";
import { api } from "../../../convex/_generated/api";
import type { Id } from "../../../convex/_generated/dataModel";
import type { CachedCase } from "../investigation/cases";
import type { PlaybackProgress } from "../investigation/investigationProgress";
import { InvestigationShell } from "../investigation/InvestigationShell";
import type { PlaybackRevision } from "../investigation/story";

export function LiveInvestigation({
  investigationId,
  input,
  focusNodeId,
  onLoadDemo,
  onPlaybackProgress,
}: {
  investigationId: Id<"investigations">;
  input: string;
  focusNodeId?: string;
  onLoadDemo?: () => void;
  onPlaybackProgress?: (progress: PlaybackProgress) => void;
}) {
  const bundle = useQuery(api.investigations.getPlayback, { investigationId });
  const latest = useMemo((): PlaybackRevision | null => {
    if (!bundle) return null;
    return {
      id: `${investigationId}@${bundle.revision}`,
      playback: bundle.playback,
    };
  }, [bundle, investigationId]);

  const empty: PlaybackRevision = useMemo(() => ({
    id: `${investigationId}@0`,
    playback: {
      investigation: { id: investigationId, question: input, claim: null, status: "queued" },
      nodes: [],
      edges: [],
      milestones: [],
      reaction: { status: "pending", buckets: [] },
      conclusion: null,
    },
  }), [investigationId, input]);

  useEffect(() => {
    if (!bundle || !onPlaybackProgress) return;
    const playback = bundle.playback;
    onPlaybackProgress({
      status: playback.investigation.status,
      nodeCount: playback.nodes.length,
      edgeCount: playback.edges.length,
      revision: bundle.revision,
    });
  }, [bundle, onPlaybackProgress]);

  if (!latest) {
    return <p className="fixture-notice connecting" role="status">Connecting to investigation…</p>;
  }

  const shellData: CachedCase = {
    id: "live",
    label: "Live investigation",
    notice: "Sources arriving",
    revision: latest,
  };

  return (
    <InvestigationShell
      data={shellData}
      input={input}
      sidebar={null}
      revision={latest}
      autoPlay={false}
      graphKey={investigationId}
      bootstrapRevision={empty}
      initialFocusNodeId={focusNodeId}
      onLoadDemo={onLoadDemo}
    />
  );
}
