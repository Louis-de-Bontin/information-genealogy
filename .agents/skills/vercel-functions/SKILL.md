---
name: vercel-functions
description: Limits and setup for running the FastAPI backend (or static JSON) on Vercel Functions. Use when deciding where the backend runs, when a request times out, or when the cached demo data must ship with a deploy.
---

# Vercel Functions for the FastAPI backend

Facts below come from vercel.com/docs (checked 12 Dec 2026 in `stack/vercel-deploy.md` and the Vercel Functions skill). Re-check https://vercel.com/docs/functions/limitations before relying on a number at the last hour.

## What works

- FastAPI runs on Vercel's Python runtime. Vercel looks for a `FastAPI` instance named `app` in `app.py`, `index.py`, `server.py`, `main.py`, `wsgi.py` or `asgi.py` (also under `src/` or `app/`).
- Custom entrypoint: `[tool.vercel] entrypoint = "backend.server:app"` in `pyproject.toml`.
- Dependencies come from `pyproject.toml` or `requirements.txt`. Local: `vercel dev`.
- The whole FastAPI app becomes one function.

## Limits

| Item | Value |
|---|---|
| Max duration with Fluid Compute | 300 s default and max on Hobby. 800 s max on Pro. |
| Bundle size | 250 MB uncompressed, 500 MB for Python |
| Request and response body | 4.5 MB |
| Time to first response byte | must start within 25 s, then may stream up to the duration cap |
| Region | one region by default (`iad1`) |

A live pipeline run (many Exa calls plus Grok judging) can exceed 300 s. So the live path must stream or run as a background job. The demo path never depends on it.

## Rules for this repo

1. The presentation path serves static cached JSON from `frontend/public/` or Convex. Static files avoid function packaging limits. Large cached JSON read by server code gets packaged into the function.
2. `GET /graph` defaults to cached mode. Live mode is opt-in with a query flag and has an Exa live-call cap (see the `exa-snapshot` skill).
3. Keys (`EXA_API_KEY`, `XAI_API_KEY`) live in Vercel env vars for the backend only. Never in the frontend project.
4. CORS: list the Vercel preview and production origins explicitly. `allow_methods` defaults to GET only.
5. Blocking client code (the sync `Exa` client) goes in plain `def` routes. Use `async def` only with async clients.

Source: https://vercel.com/docs/frameworks/backend/fastapi , https://vercel.com/docs/functions/limitations
