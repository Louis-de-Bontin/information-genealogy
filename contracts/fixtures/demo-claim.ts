/**
 * EXAMPLE DATA for frontend development only.
 * Only the Mario Nawfal X post node uses a real URL and excerpt.
 * Every other node is a placeholder to be replaced by the real Exa cache.
 * Do not treat placeholder excerpts as reporting by any real outlet or person.
 */
import type { InvestigationPlayback } from "../playback-contract";

const upstreamPublished = Date.parse("2026-11-18T14:00:00Z");
const newsAPublished = Date.parse("2026-11-19T11:00:00Z");
const newsBPublished = Date.parse("2026-11-20T09:30:00Z");
const newsCPublished = Date.parse("2026-11-21T16:00:00Z");
const aggAPublished = Date.parse("2026-11-22T08:00:00Z");
const aggBPublished = Date.parse("2026-11-22T19:00:00Z");
const marioPublished = Date.parse("2026-11-23T01:33:08Z");
const aggCPublished = Date.parse("2026-11-23T14:00:00Z");
const hardenedPublished = Date.parse("2026-11-24T10:00:00Z");
const clarifyPublished = Date.parse("2026-11-25T15:00:00Z");
const investigationComplete = Date.parse("2026-11-26T00:00:00Z");

const upstreamUrl = "https://upstream-report.example/policy-brief-2026-11-18";
const newsAUrl = "https://news-site-b.example/stories/2026-11-19/exec-warnings";
const newsBUrl = "https://news-site-b.example/stories/2026-11-20/chip-exec-ties";
const newsCUrl = "https://aggregator-a.example/2026-11-21/washington-note";
const aggAUrl = "https://aggregator-a.example/2026-11-22/second-day-roundup";
const aggBUrl = "https://aggregator-b.example/posts/88421";
const marioUrl = "https://x.com/MarioNawfal/status/2124677596520518112";
const aggCUrl = "https://aggregator-b.example/posts/88477";
const hardenedUrl = "https://social-roundup.example/thread/99102";
const clarifyUrl = "https://official-response.example/press/2026-11-25-statement";

const archivedNewsAUrl = "https://archive.example/news-site-b/2026-11-19/exec-warnings";

export const demoClaimPlayback = {
  investigation: {
    id: "demo-alice-huang-warnings",
    question: marioUrl,
    claim:
      "Trump was warned at least twice about Alice Huang's alleged Chinese intelligence ties while Jensen Huang ran Nvidia, and chose not to intervene.",
    status: "ready",
  },
  nodes: [
    {
      id: "upstream-primary",
      url: upstreamUrl,
      title: "Upstream report (placeholder): policy brief on executive warnings",
      publisher: "Upstream report (placeholder)",
      sourceType: "research",
      role: "primary_evidence",
      at: upstreamPublished,
      dateBasis: "published",
      snapshotAt: Date.parse("2026-11-19T00:00:00Z"),
      snapshotUrl: "https://archive.example/upstream/2026-11-18-brief",
      excerpt:
        "According to officials familiar with the matter, the former president was reportedly warned on more than one occasion about concerns tied to a technology executive's business relationships. Investigators have not established whether the executive knowingly assisted foreign intelligence, officials said.",
    },
    {
      id: "news-a",
      url: newsAUrl,
      title: "News site B (placeholder): coverage of repeated warnings",
      publisher: "News site B (placeholder)",
      sourceType: "news",
      role: "reports",
      at: newsAPublished,
      dateBasis: "published",
      excerpt:
        "Placeholder excerpt: the outlet describes its own reporting on warnings conveyed while a chip executive led a major manufacturer, citing the upstream brief and unnamed officials.",
    },
    {
      id: "news-b",
      url: newsBUrl,
      title: "News site B (placeholder): follow-up on ties allegation",
      publisher: "News site B (placeholder)",
      sourceType: "news",
      role: "reports",
      at: newsBPublished,
      dateBasis: "published",
      excerpt:
        "Placeholder excerpt: the story says multiple briefings were held and that the former president took no public action afterward, according to sources the outlet describes.",
    },
    {
      id: "news-c",
      url: newsCUrl,
      title: "Aggregator A (placeholder): Washington note",
      publisher: "Aggregator A (placeholder)",
      sourceType: "news",
      role: "reports",
      at: newsCPublished,
      dateBasis: "published",
      excerpt:
        "Placeholder excerpt: summarizes several outlets and notes hedged language about alleged intelligence ties that investigators have not confirmed.",
    },
    {
      id: "aggregator-a",
      url: aggAUrl,
      title: "Aggregator A (placeholder): second-day roundup",
      publisher: "Aggregator A (placeholder)",
      sourceType: "other",
      role: "repeats",
      at: aggAPublished,
      dateBasis: "published",
      excerpt:
        "Placeholder excerpt: repeats the count of warnings and the claim that no intervention followed, without adding new sourcing.",
    },
    {
      id: "aggregator-b",
      url: aggBUrl,
      title: "Aggregator B (placeholder): social desk post",
      publisher: "Aggregator B (placeholder)",
      sourceType: "social",
      role: "repeats",
      at: aggBPublished,
      dateBasis: "published",
      excerpt:
        "Placeholder excerpt: short post restating that warnings happened twice during a named CEO's tenure, linking to roundup coverage.",
    },
    {
      id: "mario-nawfal",
      url: marioUrl,
      title: "@MarioNawfal on X",
      publisher: "Mario Nawfal",
      sourceType: "social",
      role: "repeats",
      at: marioPublished,
      dateBasis: "published",
      // Full post text (X API export): data/cache/inputs/mario-nawfal-2124677596520518112.txt
      excerpt:
        "According to the NYT, Trump was warned about Alice's intelligence ties at least TWICE while Jensen was still running Nvidia.\n\nHe reportedly chose not to intervene.",
    },
    {
      id: "aggregator-c",
      url: aggCUrl,
      title: "Aggregator B (placeholder): afternoon repost",
      publisher: "Aggregator B (placeholder)",
      sourceType: "social",
      role: "repeats",
      at: aggCPublished,
      dateBasis: "published",
      excerpt:
        "Placeholder excerpt: reshares the viral post and adds commentary that investigators have not proven the underlying allegation.",
    },
    {
      id: "repeat-hardened",
      url: hardenedUrl,
      title: "Social roundup (placeholder): spy-scandal framing",
      publisher: "Social roundup (placeholder)",
      sourceType: "social",
      role: "repeats",
      at: hardenedPublished,
      dateBasis: "published",
      excerpt:
        "Placeholder excerpt: uses spy-scandal framing and states the warnings as settled fact, dropping earlier hedge words such as reportedly and alleged.",
    },
    {
      id: "official-clarifies",
      url: clarifyUrl,
      title: "Official response (placeholder): statement on unverified claims",
      publisher: "Official response (placeholder)",
      sourceType: "government",
      role: "clarifies",
      at: clarifyPublished,
      dateBasis: "published",
      excerpt:
        "Placeholder excerpt: says public discussion has outpaced what investigators have established and urges caution about attributing intelligence ties without proof.",
    },
  ],
  edges: [
    {
      id: "news-a-cites-upstream",
      fromId: "news-a",
      toId: "upstream-primary",
      kind: "cites",
      evidence: {
        url: archivedNewsAUrl,
        reason: "Placeholder: news story links to the upstream brief as its primary document.",
      },
    },
    {
      id: "news-b-cites-upstream",
      fromId: "news-b",
      toId: "upstream-primary",
      kind: "cites",
      evidence: {
        url: newsBUrl,
        reason: "Placeholder: follow-up cites the same upstream brief for the warning count.",
      },
    },
    {
      id: "news-c-cites-news-a",
      fromId: "news-c",
      toId: "news-a",
      kind: "cites",
      evidence: {
        url: newsCUrl,
        reason: "Placeholder: aggregator note points to the first news report for wording.",
      },
    },
    {
      id: "agg-a-quotes-news-c",
      fromId: "aggregator-a",
      toId: "news-c",
      kind: "quotes",
      evidence: {
        url: aggAUrl,
        reason: "Placeholder: roundup quotes the aggregator note with little added context.",
      },
    },
    {
      id: "agg-b-possible-news-b",
      fromId: "aggregator-b",
      toId: "news-b",
      kind: "possible_derivation",
      evidence: {
        url: aggBUrl,
        reason: "Placeholder: similar warning count and timeline; direct citation not shown.",
      },
    },
    {
      id: "mario-possible-news-a",
      fromId: "mario-nawfal",
      toId: "news-a",
      kind: "possible_derivation",
      evidence: {
        url: marioUrl,
        quote:
          "According to the NYT, Trump was warned about Alice's intelligence ties at least TWICE while Jensen was still running Nvidia. He reportedly chose not to intervene.",
        reason: "Post attributes a newspaper; lineage to earlier web coverage is not documented in this fixture.",
      },
    },
    {
      id: "agg-c-quotes-mario",
      fromId: "aggregator-c",
      toId: "mario-nawfal",
      kind: "quotes",
      evidence: {
        url: aggCUrl,
        reason: "Placeholder: repost embeds the Mario Nawfal post.",
      },
    },
    {
      id: "hardened-possible-mario",
      fromId: "repeat-hardened",
      toId: "mario-nawfal",
      kind: "possible_derivation",
      evidence: {
        url: hardenedUrl,
        reason: "Placeholder: harder framing follows the viral post by about a day.",
      },
    },
    {
      id: "clarifies-corrects-hardened",
      fromId: "official-clarifies",
      toId: "repeat-hardened",
      kind: "corrects",
      evidence: {
        url: clarifyUrl,
        reason: "Placeholder: response pushes back on certainty in social summaries.",
      },
    },
  ],
  milestones: [
    {
      id: "upstream-earliest",
      at: upstreamPublished,
      kind: "earliest_observed",
      title: "Earliest observed upstream brief (placeholder)",
      detail: "Hedged wording about warnings and unproven intelligence ties.",
      nodeIds: ["upstream-primary"],
      edgeIds: [],
    },
    {
      id: "wording-hardens",
      at: hardenedPublished,
      kind: "wording_changed",
      title: "Hedges drop in social repetition (placeholder)",
      detail: "Alleged ties and warnings shift from reportedly and alleged to spy-scandal certainty in a roundup post.",
      nodeIds: ["upstream-primary", "mario-nawfal", "repeat-hardened"],
      edgeIds: ["hardened-possible-mario"],
    },
    {
      id: "claim-spreads",
      at: marioPublished,
      kind: "spread",
      title: "High-reach X post amplifies the claim",
      detail: "The Mario Nawfal post reaches a large audience; fixture metrics are illustrative except the real URL and excerpt.",
      nodeIds: ["mario-nawfal", "aggregator-c"],
      edgeIds: ["agg-c-quotes-mario"],
    },
    {
      id: "official-responds",
      at: clarifyPublished,
      kind: "official_response",
      title: "Placeholder official cautions on unverified claims",
      detail: "Statement stresses investigators have not established the underlying allegation.",
      nodeIds: ["official-clarifies"],
      edgeIds: ["clarifies-corrects-hardened"],
    },
  ],
  reaction: {
    status: "unavailable",
    buckets: [],
  },
  conclusion: {
    asOf: investigationComplete,
    assessment: "unresolved",
    summary:
      "In this EXAMPLE trace, wording traces to a single upstream placeholder brief with hedged language, hardens as aggregators and social accounts repeat it, and the Mario Nawfal post cites a newspaper without establishing chain-of-custody here. Investigators have not established that the technology executive knowingly assisted foreign intelligence.",
    evidenceNodeIds: ["upstream-primary", "mario-nawfal", "repeat-hardened", "official-clarifies"],
    unresolved: [
      "Whether the newspaper story cited on X matches the upstream brief.",
      "What investigators have actually established about intelligence ties.",
    ],
  },
} satisfies InvestigationPlayback;