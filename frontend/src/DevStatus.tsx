import { useEffect, useState } from "react";
import "./index.css";

const apiBase =
  import.meta.env.VITE_API_URL?.replace(/\/$/, "") ?? "http://127.0.0.1:8000";

type Health = { status: string };

type Playback = {
  investigation?: { claim?: string };
  nodes?: unknown[];
};

export default function DevStatus() {
  const [health, setHealth] = useState<"loading" | "ok" | "error">("loading");
  const [playback, setPlayback] = useState<Playback | null>(null);
  const [playbackError, setPlaybackError] = useState<string | null>(null);

  const convexUrl = import.meta.env.VITE_CONVEX_URL;
  const convexConfigured = Boolean(convexUrl && convexUrl.trim().length > 0);

  useEffect(() => {
    let cancelled = false;

    async function load() {
      try {
        const healthRes = await fetch(`${apiBase}/health`);
        if (!healthRes.ok) throw new Error(`health ${healthRes.status}`);
        const healthJson = (await healthRes.json()) as Health;
        if (!cancelled) {
          setHealth(healthJson.status === "ok" ? "ok" : "error");
        }

        const playbackRes = await fetch(`${apiBase}/playback`);
        if (!playbackRes.ok) throw new Error(`playback ${playbackRes.status}`);
        const playbackJson = (await playbackRes.json()) as Playback;
        if (!cancelled) {
          setPlayback(playbackJson);
          setPlaybackError(null);
        }
      } catch (e) {
        if (!cancelled) {
          setHealth("error");
          setPlaybackError(e instanceof Error ? e.message : "request failed");
        }
      }
    }

    void load();
    return () => {
      cancelled = true;
    };
  }, []);

  const nodeCount = playback?.nodes?.length ?? null;
  const claim = playback?.investigation?.claim;

  return (
    <main className="dev-status">
      <h1>Information Genealogy</h1>
      <p className="subtitle">Local dev status (cached playback via FastAPI)</p>

      <dl>
        <dt>API</dt>
        <dd>
          {health === "loading" && "checking…"}
          {health === "ok" && (
            <span className="status-ok">ok — {apiBase}</span>
          )}
          {health === "error" && (
            <span className="status-bad">
              unreachable — {playbackError ?? "see browser console"}
            </span>
          )}
        </dd>

        <dt>Convex</dt>
        <dd>
          {convexConfigured ? (
            <span className="status-ok">VITE_CONVEX_URL set</span>
          ) : (
            <span>not configured (optional)</span>
          )}
        </dd>

        <dt>Playback nodes</dt>
        <dd>
          {nodeCount !== null ? nodeCount : playbackError ? "—" : "loading…"}
        </dd>

        <dt>API docs</dt>
        <dd>
          <a href={`${apiBase}/docs`} target="_blank" rel="noreferrer">
            Open FastAPI docs
          </a>
        </dd>
      </dl>

      {claim ? (
        <p className="claim">{claim}</p>
      ) : (
        health === "ok" &&
        !playbackError && <p className="claim">Loading claim from /playback…</p>
      )}
    </main>
  );
}
