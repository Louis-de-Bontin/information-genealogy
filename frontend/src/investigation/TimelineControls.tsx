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
const railTime = new Intl.DateTimeFormat("en", { hour: "2-digit", minute: "2-digit", hourCycle: "h23", timeZone: "UTC" });
const majorLabels = new Map([
  ["wording_changed", "Wording changed"],
  ["correction", "Correction"],
  ["retraction", "Retraction"],
]);

export function majorEventLabel(kind: string) {
  return majorLabels.get(kind);
}

export function TimelineControls({ story, cursor, activeChapterAt, onSeek }: RailProps) {
  const span = story.end - story.start;
  if (!story.hasTimeline) return null;
  const percentAt = (at: number) => span ? Math.max(0, Math.min(100, (at - story.start) / span * 100)) : 0;
  const progress = percentAt(cursor);
  const date = railDate.format(cursor);
  const active = story.beats.find((beat) => beat.at === activeChapterAt);
  const eventLabel = active ? majorEventLabel(active.kind) : undefined;
  const atEvent = Boolean(eventLabel && active?.at === cursor);
  const edge = progress > 96 ? "top" : progress < 4 ? "bottom" : undefined;

  return (
    <aside className="timeline-rail" aria-label="Historical timeline, oldest at bottom">
      <div className="timeline-track">
        <div className="track-progress" style={{ height: progress + "%" }} />
        {story.beats.map((beat) => (
          <button
            key={beat.at}
            type="button"
            className="rail-chapter"
            data-major={majorEventLabel(beat.kind) ? beat.kind : undefined}
            aria-label={"Jump to " + fullDateLabel.format(beat.at) + " · " + beat.title}
            title={beat.title}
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
        {progress > 14 ? <span className="rail-end rail-start" aria-hidden="true">{railDate.format(story.start)}</span> : null}
        {progress < 86 ? <span className="rail-end rail-finish" aria-hidden="true">{railDate.format(story.end)}</span> : null}
        <div className="rail-cursor" style={{ bottom: progress + "%" }} data-tone={eventLabel ? active?.kind : undefined}
          data-event={atEvent ? "" : undefined} data-edge={edge} aria-hidden="true">
          {atEvent ? <i className="event-sparks" key={activeChapterAt} /> : null}
          <div className="rail-tag">
            <strong key={date}>{date}</strong>
            {active && eventLabel ? (
              <div className="rail-event-detail" key={active.id}>
                <div>
                  <b>{eventLabel}</b>
                  <small>{railTime.format(active.at)} UTC</small>
                </div>
              </div>
            ) : null}
          </div>
        </div>
      </div>
    </aside>
  );
}
