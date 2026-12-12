import { useCallback, useEffect, useReducer } from "react";
import { compileStory, offsetAt, timeAt, type PlaybackRevision, type Story } from "./story";

interface Clock {
  revision: PlaybackRevision;
  story: Story;
  offset: number;
  playing: boolean;
}

type ClockAction =
  | { type: "tick"; elapsed: number }
  | { type: "pause" }
  | { type: "seek"; at: number }
  | { type: "toggle" }
  | { type: "replay"; revision: PlaybackRevision }
  | { type: "preview"; revision: PlaybackRevision };

export function startClock(revision: PlaybackRevision, autoPlay: boolean): Clock {
  const story = compileStory(revision);
  const playing = autoPlay && story.hasTimeline;
  return { revision, story, offset: playing ? 0 : story.duration, playing };
}

export function updateClock(clock: Clock, action: ClockAction): Clock {
  const { story } = clock;
  switch (action.type) {
    case "tick": {
      if (!clock.playing || action.elapsed <= 0) return clock;
      const offset = Math.min(story.duration, clock.offset + action.elapsed);
      return { ...clock, offset, playing: offset < story.duration };
    }
    case "pause":
      return clock.playing ? { ...clock, playing: false } : clock;
    case "seek":
      return {
        ...clock,
        offset: action.at >= story.end ? story.duration : offsetAt(story, action.at),
        playing: false,
      };
    case "toggle":
      if (!story.hasTimeline) return clock;
      return clock.playing
        ? { ...clock, playing: false }
        : { ...clock, playing: true, offset: clock.offset >= story.duration ? 0 : clock.offset };
    case "replay":
      return isNewReadyRevision(clock.revision, action.revision) ? startClock(action.revision, true) : clock;
    case "preview": {
      if (clock.playing) return clock;
      const pinnedId = clock.revision.playback.investigation.id;
      const incomingId = action.revision.playback.investigation.id;
      if (pinnedId !== incomingId) {
        return startClock(action.revision, false);
      }
      const nextStory = compileStory(action.revision);
      const holdAtEnd = clock.offset >= clock.story.duration - 1;
      return {
        revision: action.revision,
        story: nextStory,
        offset: holdAtEnd ? nextStory.duration : Math.min(clock.offset, nextStory.duration),
        playing: false,
      };
    }
  }
}

function isNewReadyRevision(pinned: PlaybackRevision, incoming: PlaybackRevision) {
  return incoming.playback.investigation.id === pinned.playback.investigation.id
    && incoming.id !== pinned.id
    && incoming.playback.investigation.status === "ready";
}

export function useStoryController(
  latest: PlaybackRevision,
  autoPlay: boolean,
  bootstrapRevision?: PlaybackRevision,
) {
  const [clock, dispatch] = useReducer(
    updateClock,
    { latest: bootstrapRevision ?? latest, autoPlay },
    (initial) => startClock(initial.latest, initial.autoPlay),
  );

  useEffect(() => {
    if (!clock.playing) return;
    let lastTick = performance.now();
    const resetTick = () => { lastTick = performance.now(); };
    const timer = window.setInterval(() => {
      const now = performance.now();
      const elapsed = Math.min(now - lastTick, 100);
      lastTick = now;
      if (!document.hidden) dispatch({ type: "tick", elapsed });
    }, 33);
    document.addEventListener("visibilitychange", resetTick);
    return () => {
      window.clearInterval(timer);
      document.removeEventListener("visibilitychange", resetTick);
    };
  }, [clock.playing, clock.revision.id]);

  const pause = useCallback(() => dispatch({ type: "pause" }), []);
  const applyPreview = useCallback(
    (revision: PlaybackRevision) => dispatch({ type: "preview", revision }),
    [],
  );

  return {
    playback: clock.revision.playback,
    revisionId: clock.revision.id,
    story: clock.story,
    cursor: timeAt(clock.story, clock.offset),
    playing: clock.playing,
    atEnd: clock.offset >= clock.story.duration,
    updateAvailable: isNewReadyRevision(clock.revision, latest),
    pause,
    seek: (at: number) => dispatch({ type: "seek", at }),
    toggle: () => dispatch({ type: "toggle" }),
    replayLatest: () => dispatch({ type: "replay", revision: latest }),
    applyPreview,
  };
}
