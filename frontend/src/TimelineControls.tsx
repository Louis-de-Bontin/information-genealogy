import { fullDateLabel, type Story } from "./story";

interface PlaybackControlsProps {
  playing: boolean;
  atEnd: boolean;
  onToggle: () => void;
}

export function PlaybackControls({ playing, atEnd, onToggle }: PlaybackControlsProps) {
  return (
    <button type="button" className="play-button" onClick={onToggle}>
      <span aria-hidden="true">{playing ? "Ⅱ" : "▶"}</span>
      {playing ? "Pause" : atEnd ? "Replay story" : "Play story"}
    </button>
  );
}

interface RailProps {
  story: Story;
  cursor: number;
  activeChapterAt?: number;
  onSeek: (at: number) => void;
}

const railDate = new Intl.DateTimeFormat("en", { month: "short", day: "numeric", timeZone: "UTC" });

export function TimelineControls({ story, cursor, activeChapterAt, onSeek }: RailProps) {
  const span = story.end - story.start;
  if (!story.hasTimeline) return null;
  const percentAt = (at: number) => span ? Math.max(0, Math.min(100, (at - story.start) / span * 100)) : 0;
  const progress = percentAt(cursor);
  const date = railDate.format(cursor);

  return (
    <aside className="timeline-rail" aria-label="Historical timeline, oldest at bottom">
      <div className="timeline-track">
        <div className="track-progress" style={{ height: progress + "%" }} />
        {story.beats.map((beat) => (
          <button
            key={beat.at}
            type="button"
            className="rail-chapter"
            aria-label={"Jump to " + fullDateLabel.format(beat.at) + " · " + beat.title}
            aria-current={activeChapterAt === beat.at ? "step" : undefined}
            style={{ bottom: percentAt(beat.at) + "%" }}
            onClick={() => onSeek(beat.at)}
          />
        ))}
        {span > 0 ? (
          <input
            className="rail-range"
            type="range"
            min={0}
            max={1_000}
            step={1}
            value={Math.round(progress * 10)}
            aria-label="Historical date"
            aria-orientation="vertical"
            aria-valuetext={fullDateLabel.format(cursor)}
            onChange={(event) => onSeek(story.start + Math.round(Number(event.target.value) / 1_000 * span))}
          />
        ) : null}
        <div className="rail-cursor" style={{ bottom: progress + "%" }} aria-hidden="true">
          <span key={date}>{date}</span>
        </div>
      </div>
    </aside>
  );
}
