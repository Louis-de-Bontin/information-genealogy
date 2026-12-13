import { INPUT_CACHE_MS } from "./normalizeInput";

/** In-flight investigations with no publishes yet may be retried after this age. */
export const STALE_IN_PROGRESS_MS = 2 * 60 * 1000;

export function isActiveCacheCandidate(
  doc: {
    cancelled: boolean;
    revision: number;
    playback: { investigation: { status: string } };
    _creationTime: number;
  },
  now: number,
) {
  if (doc.cancelled) return false;
  const status = doc.playback.investigation.status;
  if (status === "failed") return false;
  if (status === "ready") {
    return now - doc._creationTime < INPUT_CACHE_MS;
  }
  if (status === "queued" || status === "researching") {
    if (doc.revision === 0 && now - doc._creationTime > STALE_IN_PROGRESS_MS) {
      return false;
    }
    return now - doc._creationTime < INPUT_CACHE_MS;
  }
  return false;
}