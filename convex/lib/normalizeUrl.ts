const TRACKING = new Set([
  "utm_source",
  "utm_medium",
  "utm_campaign",
  "utm_term",
  "utm_content",
  "fbclid",
  "gclid",
  "mc_cid",
  "mc_eid",
]);

const HOST_ALIASES: Record<string, string> = {
  "twitter.com": "x.com",
  "www.twitter.com": "x.com",
  "mobile.twitter.com": "x.com",
};

export function normalizeUrl(url: string): string {
  const raw = url.trim();
  if (!raw) return "";
  const withScheme = /^https?:\/\//i.test(raw) ? raw : `https://${raw}`;
  const parsed = new URL(withScheme);
  let host = parsed.hostname.toLowerCase().replace(/^www\./, "");
  host = HOST_ALIASES[host] ?? host;
  let path = parsed.pathname || "/";
  if (path !== "/" && path.endsWith("/")) path = path.slice(0, -1);
  const params = new URLSearchParams(parsed.search);
  const kept = new URLSearchParams();
  for (const [key, value] of params.entries()) {
    if (!TRACKING.has(key.toLowerCase())) kept.append(key, value);
  }
  const query = kept.toString();
  return `${parsed.protocol}//${host}${path}${query ? `?${query}` : ""}`;
}

export function looksLikeUrl(text: string): boolean {
  const t = text.trim();
  if (/^https?:\/\//i.test(t)) return true;
  return /^[a-z0-9-]+\.[a-z]{2,}(\/|$)/i.test(t);
}