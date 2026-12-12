import { demoClaimRealPlayback } from "../../contracts/fixtures/demo-claim-real";
import { fictionalPlayback } from "../../contracts/fixtures/riverton";
import type { PlaybackRevision } from "./story";

export interface CachedCase {
  id: string;
  label: string;
  notice: string;
  revision: PlaybackRevision;
  wordingPairs?: Readonly<Record<string, readonly [earlier: string, later: string]>>;
}

export const rivertonCase: CachedCase = {
  id: "riverton",
  label: "Riverton transit",
  notice: "Fictional investigation",
  revision: {
    id: "riverton-fixture-v1",
    playback: fictionalPlayback,
    answers: {
      "pilot-is-earliest-observed": "The pilot measured how often 120 participants drove. It did not measure how many commuters stopped driving.",
      "daily-changes-the-claim": "A newspaper reports a citywide drop, but the pilot only shows that some participants drove less often.",
      "city-responds": "The transit office confirms that the statistic applies to pilot participants.",
      "daily-retracts": "The Daily has withdrawn the citywide figure. How many commuters stopped driving remains unknown.",
    },
  },
};

export const stageCase: CachedCase = {
  id: "mario",
  label: "Mario Nawfal post",
  notice: "Cached research · No live search",
  wordingPairs: {
    "m-nov10": ["nyt-oct29", "nyt-nov10"],
    "m-hedges": ["nyt-nov22", "vinnews-nov22"],
    "m-nov22": ["nyt-oct29", "nyt-nov22"],
    "m-stronger": ["nyt-nov22", "yahoo-nov24"],
  },
  revision: {
    id: "mario-stage-v1",
    playback: {
      ...demoClaimRealPlayback,
      milestones: demoClaimRealPlayback.milestones.map((milestone) => {
        switch (milestone.id) {
          case "m-earliest":
            return {
              ...milestone,
              detail: "The earliest retrieved report describes one briefing and says no action followed.",
              nodeIds: ["nyt-oct29"],
              edgeIds: [],
            };
          case "m-hedges":
            return {
              ...milestone,
              detail: "VINnews added qualifiers and omitted the phrase about intervening.",
              nodeIds: ["nyt-nov22", "vinnews-nov22"],
              edgeIds: ["e-vinnews-nov22"],
            };
          default:
            return milestone;
        }
      }),
    },
    answers: {
      "m-earliest": "The first retrieved New York Times article describes one briefing and says no action followed.",
      "m-nov10": "The Times later reported that this was at least the second briefing.",
      "m-abc": "ABC separately reported two briefings, citing unnamed sources. Their overlap with the Times’ sources is unknown.",
      "m-nov22": "The Times attributed the account of at least two briefings, and the reported reluctance to intervene, to unnamed officials.",
    },
  },
};

export const cachedCases: readonly CachedCase[] = [stageCase, rivertonCase];

function normalize(input: string) {
  return input.trim().replace(/\s+/g, " ").toLowerCase();
}

export function findCachedCase(input: string) {
  const key = normalize(input);
  return cachedCases.find(({ label, revision: { playback } }) =>
    [label, playback.investigation.question, playback.investigation.claim ?? ""].some(
      (accepted) => accepted && normalize(accepted) === key,
    ),
  );
}
