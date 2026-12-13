import type { MatchResult } from "../api/match";

export function MatchBanner({
  match,
  onOpenExisting,
  onRunFresh,
  onAddVariant,
  onTraceSeparately,
}: {
  match: MatchResult;
  onOpenExisting: () => void;
  onRunFresh: () => void;
  onAddVariant?: () => void;
  onTraceSeparately?: () => void;
}) {
  if (match.kind === "fresh" || match.kind === "unrelated" || match.kind === "skipped") {
    return null;
  }

  const title =
    match.kind === "url_hit"
      ? "This page is already in a traced graph"
      : match.kind === "same"
        ? "Already traced"
        : "Related claim found";

  const detail = match.reason ?? (match.kind === "variant" ? "This looks like a variant of an existing trace." : "");

  return (
    <section className="match-banner" role="status" aria-live="polite">
      <p className="kicker">Match</p>
      <h2>{title}</h2>
      {detail ? <p className="match-detail">{detail}</p> : null}
      {match.matchedClaim ? <p className="match-claim">Existing: {match.matchedClaim}</p> : null}
      <div className="match-actions">
        <button type="button" onClick={onOpenExisting}>
          Open existing graph
        </button>
        {match.kind === "variant" && onAddVariant ? (
          <button type="button" className="match-primary" onClick={onAddVariant}>
            Add to existing graph
          </button>
        ) : null}
        {match.kind === "variant" && onTraceSeparately ? (
          <button type="button" onClick={onTraceSeparately}>
            Trace separately
          </button>
        ) : null}
        <button type="button" onClick={onRunFresh}>
          {match.kind === "url_hit" ? "Trace this page fresh" : "Run fresh trace"}
        </button>
      </div>
    </section>
  );
}