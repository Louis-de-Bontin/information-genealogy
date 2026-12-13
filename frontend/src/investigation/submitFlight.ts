/** Ensures only one investigation submit runs at a time per guard instance. */

export type SubmitFlightGuard = {
  tryAcquire: () => boolean;
  release: () => void;
  isInFlight: () => boolean;
};

export function createSubmitFlightGuard(): SubmitFlightGuard {
  let inFlight = false;
  return {
    tryAcquire() {
      if (inFlight) return false;
      inFlight = true;
      return true;
    },
    release() {
      inFlight = false;
    },
    isInFlight() {
      return inFlight;
    },
  };
}