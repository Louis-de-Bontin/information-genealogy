/** Runtime settings read from Vite env (repo root `.env`). */

/** FastAPI backend that runs the pipeline (`backend/app/main.py`). */
export const apiBase = (import.meta.env.VITE_API_URL?.trim() || "http://127.0.0.1:8000").replace(/\/$/, "");

/** Convex deployment URL. Empty means the app runs without Convex. */
export const convexUrl = (() => {
  const fromVite = import.meta.env.VITE_CONVEX_URL?.trim();
  if (fromVite) return fromVite;
  return typeof __APP_CONVEX_URL__ === "string" ? __APP_CONVEX_URL__.trim() : "";
})();
