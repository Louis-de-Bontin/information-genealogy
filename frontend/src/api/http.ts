import { apiBase } from "../config";

/** Fetch JSON from the FastAPI backend and turn failures into readable errors. */
export async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  let res: Response;
  try {
    res = await fetch(`${apiBase}${path}`, init);
  } catch {
    throw new Error(`Cannot reach the API at ${apiBase}. Start it with \`npm run dev\` from the repo root.`);
  }
  if (!res.ok) {
    const body = await res.text().catch(() => "");
    let detail = body.trim();
    try {
      const parsed = JSON.parse(body) as { detail?: unknown };
      if (typeof parsed.detail === "string") detail = parsed.detail;
    } catch {
      /* plain text body */
    }
    throw new Error(detail ? `${detail.slice(0, 240)} (${res.status})` : `API request failed (${res.status})`);
  }
  return (await res.json()) as T;
}
