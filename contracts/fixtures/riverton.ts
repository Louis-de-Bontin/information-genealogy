import type { InvestigationPlayback } from "../playback-contract";

const pilotPublished = Date.parse("2026-06-02T09:00:00Z");
const storyPublished = Date.parse("2026-06-04T10:00:00Z");
const roundupPublished = Date.parse("2026-06-05T13:00:00Z");
const socialPostPublished = Date.parse("2026-06-05T18:15:00Z");
const cityResponse = Date.parse("2026-06-06T15:00:00Z");
const retractionPublished = Date.parse("2026-06-08T12:00:00Z");
const investigationComplete = Date.parse("2026-06-10T00:00:00Z");

const pilotUrl = "https://city.riverton.example/transit/pilot-results";
const storyUrl = "https://daily.riverton.example/transport/cheaper-bus-fares";
const archivedStoryUrl = "https://archive.riverton.example/daily/2026-06-05/bus-fares";
const roundupUrl = "https://metro.riverton.example/roundup/june-5";
const socialPostUrl = "https://social.riverton.example/posts/103";
const clarificationUrl = "https://city.riverton.example/transit/pilot-clarification";

/** Fictional data. Import this anywhere that would read the live query result. */
export const fictionalPlayback = {
  investigation: {
    id: "riverton-bus-pilot",
    question: "Did 40% of Riverton commuters stop driving after bus fares dropped?",
    claim: "40% of Riverton commuters stopped driving after bus fares dropped.",
    status: "ready",
  },
  nodes: [
    {
      id: "pilot",
      url: pilotUrl,
      title: "Reduced-fare bus pilot results",
      publisher: "Riverton Transit Office",
      sourceType: "government",
      role: "primary_evidence",
      at: pilotPublished,
      dateBasis: "published",
      excerpt: "Forty percent of the 120 pilot participants reported driving less often.",
    },
    {
      id: "daily-original",
      url: storyUrl,
      title: "40% of Riverton commuters stopped driving after bus fares fell",
      publisher: "Riverton Daily",
      sourceType: "news",
      role: "reports",
      at: storyPublished,
      dateBasis: "published",
      snapshotAt: Date.parse("2026-06-05T08:30:00Z"),
      snapshotUrl: archivedStoryUrl,
      excerpt: "The city’s pilot shows 40% of Riverton commuters stopped driving.",
    },
    {
      id: "roundup",
      url: roundupUrl,
      title: "How cheaper buses changed the city",
      publisher: "Metro Roundup",
      sourceType: "news",
      role: "repeats",
      at: roundupPublished,
      dateBasis: "published",
      excerpt: "The Daily reports that 40% of Riverton commuters stopped driving.",
    },
    {
      id: "social-post",
      url: socialPostUrl,
      title: "Post about the fare pilot",
      publisher: "Riverton Streets account",
      sourceType: "social",
      role: "repeats",
      at: socialPostPublished,
      dateBasis: "published",
      excerpt: "40% of Riverton commuters stopped driving. Cut fares everywhere.",
    },
    {
      id: "city-clarification",
      url: clarificationUrl,
      title: "What our bus pilot measured",
      publisher: "Riverton Transit Office",
      sourceType: "government",
      role: "clarifies",
      at: cityResponse,
      dateBasis: "published",
      excerpt: "The survey covered pilot participants. It measured driving less often.",
    },
    {
      id: "daily-retraction",
      url: storyUrl,
      title: "Retraction of our citywide commuting figure",
      publisher: "Riverton Daily",
      sourceType: "news",
      role: "retracts",
      at: retractionPublished,
      dateBasis: "updated",
      excerpt: "We retract the citywide figure. The survey covered 120 pilot participants.",
    },
  ],
  edges: [
    {
      id: "daily-cites-pilot",
      fromId: "daily-original",
      toId: "pilot",
      kind: "cites",
      evidence: {
        url: archivedStoryUrl,
        quote: "The city’s pilot shows 40% of Riverton commuters stopped driving.",
        reason: "The archived story links the words “city’s pilot” to the pilot report.",
      },
    },
    {
      id: "roundup-quotes-daily",
      fromId: "roundup",
      toId: "daily-original",
      kind: "quotes",
      evidence: {
        url: roundupUrl,
        quote: "The Daily reports that 40% of Riverton commuters stopped driving.",
        reason: "The roundup names the Daily and links to its article.",
      },
    },
    {
      id: "post-possibly-repeats-daily",
      fromId: "social-post",
      toId: "daily-original",
      kind: "possible_derivation",
      evidence: {
        url: socialPostUrl,
        quote: "40% of Riverton commuters stopped driving.",
        reason: "The post repeats the distinctive citywide wording. Its origin is unconfirmed.",
      },
    },
    {
      id: "daily-retracts-original",
      fromId: "daily-retraction",
      toId: "daily-original",
      kind: "retracts",
      evidence: {
        url: storyUrl,
        quote: "We retract the citywide figure. The survey covered 120 pilot participants.",
        reason: "The Daily says its original story generalized a survey of pilot participants.",
      },
    },
    {
      id: "retraction-cites-clarification",
      fromId: "daily-retraction",
      toId: "city-clarification",
      kind: "cites",
      evidence: {
        url: storyUrl,
        reason: "The retraction links to the transit office’s explanation of the survey.",
      },
    },
  ],
  milestones: [
    {
      id: "pilot-is-earliest-observed",
      at: pilotPublished,
      kind: "earliest_observed",
      title: "The city publishes its pilot results",
      detail: "Forty percent of the 120 pilot participants reported driving less often.",
      nodeIds: ["pilot"],
      edgeIds: [],
    },
    {
      id: "daily-changes-the-claim",
      at: storyPublished,
      kind: "wording_changed",
      title: "The Daily turns a pilot result into a citywide claim",
      detail: "“Driving less often” among participants became “stopped driving” among city commuters.",
      nodeIds: ["pilot", "daily-original"],
      edgeIds: ["daily-cites-pilot"],
    },
    {
      id: "city-responds",
      at: cityResponse,
      kind: "official_response",
      title: "The transit office clarifies who was surveyed",
      detail: "The office confirms that the survey covered people enrolled in the pilot.",
      nodeIds: ["city-clarification"],
      edgeIds: [],
    },
    {
      id: "daily-retracts",
      at: retractionPublished,
      kind: "retraction",
      title: "Riverton Daily retracts its citywide figure",
      detail: "The Daily retracts the figure because the survey covered 120 pilot participants.",
      nodeIds: ["daily-retraction", "daily-original", "city-clarification"],
      edgeIds: ["daily-retracts-original", "retraction-cites-clarification"],
    },
  ],
  reaction: {
    status: "available",
    buckets: [
      {
        id: "x-after-report",
        kind: "x_sample",
        startAt: storyPublished,
        endAt: cityResponse,
        sampleSize: 12,
        counts: { repeatsClaim: 9, questionsClaim: 2, sharesCorrection: 0, other: 1 },
        method: "Fictional sample for the claim search over this date range.",
        exampleUrls: [socialPostUrl],
      },
      {
        id: "x-after-clarification",
        kind: "x_sample",
        startAt: cityResponse,
        endAt: retractionPublished,
        sampleSize: 14,
        counts: { repeatsClaim: 4, questionsClaim: 5, sharesCorrection: 4, other: 1 },
        method: "Fictional sample for the same claim search over this date range.",
        exampleUrls: ["https://social.riverton.example/posts/117"],
      },
      {
        id: "x-after-retraction",
        kind: "x_sample",
        startAt: retractionPublished,
        endAt: investigationComplete,
        sampleSize: 16,
        counts: { repeatsClaim: 2, questionsClaim: 2, sharesCorrection: 11, other: 1 },
        method: "Fictional sample for the same claim search over this date range.",
        exampleUrls: ["https://social.riverton.example/posts/125"],
      },
    ],
  },
  conclusion: {
    asOf: investigationComplete,
    assessment: "unresolved",
    summary:
      "The city surveyed 120 bus pilot participants. Forty percent reported driving less often. Riverton Daily changed both the population and the behavior in its story, then retracted the citywide figure.",
    evidenceNodeIds: ["pilot", "daily-original", "city-clarification", "daily-retraction"],
    unresolved: ["The research did not establish how many commuters across the whole city stopped driving."],
  },
} satisfies InvestigationPlayback;