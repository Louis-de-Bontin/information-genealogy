import { demoClaimRealPlayback } from "../../../contracts/fixtures/demo-claim-real";
import type { PlaybackRevision } from "./story";

export interface FeaturedFinding {
  heading: string;
  detail: string;
  sources: readonly { id: string; quote: string }[];
}

export interface CachedCase {
  id: string;
  label: string;
  notice: string;
  revision: PlaybackRevision;
  wordingPairs?: Readonly<Record<string, readonly [earlier: string, later: string]>>;
  finding?: FeaturedFinding;
}

export const stageCase: CachedCase = {
  id: "mario",
  label: "Mario Nawfal post (saved research)",
  notice: "Saved research from earlier live Exa + Grok runs",
  finding: {
    heading: "How the wording changed",
    detail: "The Times went from one reported briefing to at least two. Some relays changed “did not want to intervene” to “refused.” Later reporting found disagreement over what the intelligence showed.",
    sources: [
      { id: "nyt-nov22", quote: "the president downplayed the concerns and made clear he did not want to intervene in the matter." },
      { id: "abc-nov16", quote: "The president did not take any action at the time, the sources said." },
      { id: "reuters-nov25", quote: "Reuters reported that officials differed over what the intelligence established." },
    ],
  },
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
      "mw-pbs-nov23": "Trump declined to discuss the briefings when PBS asked him directly.",
      "mw-reuters-nov25": "The briefing count and the underlying allegation remain separate questions. Later reporting found officials disagreed on what the intelligence showed.",
      conclusion: "The New York Times and ABC News reported that Trump was briefed at least twice and did not intervene. We found no on-record confirmation.",
    },
  },
};

export const cachedCases: readonly CachedCase[] = [stageCase];
