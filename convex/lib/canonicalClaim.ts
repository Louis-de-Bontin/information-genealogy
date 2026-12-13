const STOP = new Set([
  "that", "this", "with", "from", "have", "were", "been", "they", "their", "about",
  "while", "which", "would", "could", "should", "there", "these", "those", "into",
  "than", "then", "when", "what", "will", "also", "said", "says", "more", "most",
  "only", "just", "very", "such", "other",
]);

export function canonicalizeClaim(claim: string): string {
  let text = claim.trim().toLowerCase().replace(/%/g, " percent ");
  text = text.replace(/[^\w\s]/g, " ").replace(/\s+/g, " ").trim();
  const tokens = text.split(" ").filter((t) => t.length > 2 && !STOP.has(t)).sort();
  return tokens.length ? tokens.join(" ") : text;
}