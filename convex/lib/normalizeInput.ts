/** Match frontend `cases.ts` normalization for input cache keys. */
export function normalizeInput(input: string): string {
  return input.trim().replace(/\s+/g, " ").toLowerCase();
}

export const INPUT_CACHE_MS = 3 * 60 * 60 * 1000;