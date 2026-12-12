import type { SourceNode, SourceRelationship } from "./playback-contract";

export const sourceStyle = {
  government: { label: "Government", color: "#6ee1b5", lane: 1.8 },
  research: { label: "Research", color: "#91c9fd", lane: 1.15 },
  news: { label: "News", color: "#e8b86d", lane: 0.38 },
  social: { label: "Social", color: "#c8a7f1", lane: -0.64 },
  other: { label: "Other", color: "#a8b8c3", lane: -1.52 },
} satisfies Record<SourceNode["sourceType"], { label: string; color: string; lane: number }>;

export const relationshipLabel = {
  cites: "Cites",
  quotes: "Quotes",
  possible_derivation: "Possible derivation",
  corrects: "Corrects",
  retracts: "Retracts",
} satisfies Record<SourceRelationship["kind"], string>;

export const connectionStyle = {
  documented: { label: "Citation or quote", color: "#9fcde8" },
  inferred: { label: "Inferred connection", color: "#b2a1d9" },
  revision: { label: "Correction or retraction", color: "#ffc18a" },
};

export function connectionKind(kind: SourceRelationship["kind"]): keyof typeof connectionStyle {
  switch (kind) {
    case "possible_derivation": return "inferred";
    case "corrects":
    case "retracts": return "revision";
    default: return "documented";
  }
}
