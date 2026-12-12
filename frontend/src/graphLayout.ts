import type { SourceNode } from "./playback-contract";
import { sourceStyle } from "./sourceStyle";

export const plotHeight = 13.6;
const day = 86_400_000;
const columns = Array.from({ length: 13 }, (_, index) => (index - 6) * 0.53);

export function createGraphLayout(start: number, end: number) {
  const duration = Math.max(end - start, 1);
  const occupied: { x: number; y: number }[] = [];
  const yAt = (at: number) => -plotHeight / 2 + ((at - start) / duration) * plotHeight;

  return {
    yAt,
    place(at: number, type: SourceNode["sourceType"], id: string) {
      const y = yAt(at);
      let phase = 0;
      for (const letter of id) phase = (phase * 31 + letter.charCodeAt(0)) % 997;
      const preferred = Math.sin(y * 0.58 + phase * 0.018) * 2.35 + sourceStyle[type].lane * 0.36;
      const neighbors = occupied.filter((point) => Math.abs(point.y - y) < 0.53);
      const ranked = columns.map((x) => ({
        x,
        collisions: neighbors.filter((point) => point.x === x).length,
      })).sort((a, b) =>
        a.collisions - b.collisions || Math.abs(a.x - preferred) - Math.abs(b.x - preferred),
      );
      const { x, collisions } = ranked[0];
      occupied.push({ x, y });
      return {
        x,
        y,
        z: Math.sin(at / day * 4.1 + x * 2.4 + collisions * 1.7) * 0.68,
      };
    },
  };
}
