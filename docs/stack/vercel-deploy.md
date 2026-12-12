# Vercel deploy cheat sheet

Verified 12 Dec 2026 against vercel.com/docs.

## React + Vite frontend
- From the project root: install the Vercel CLI and run `vercel`. Git integration gives preview URLs per pull request.
- Client env vars must be prefixed `VITE_` (e.g. `VITE_API_URL`). Anything with that prefix is visible in the browser, so never put API keys there.
- SPA deep links: add `vercel.json` with a rewrite `{"source": "/(.*)", "destination": "/index.html"}`.
- Source: https://vercel.com/docs/frameworks/frontend/vite

## Next.js
- Zero-config on Vercel (general platform behavior; not separately re-checked today).

## Can FastAPI run on Vercel? Yes.
- "Deploy a FastAPI app to Vercel with the Python runtime and Vercel Functions. Vercel looks for a `FastAPI` instance named `app`" at `app.py`, `index.py`, `server.py`, `main.py`, `wsgi.py` or `asgi.py` (also inside `src/` or `app/`).
- Custom location: `[tool.vercel] entrypoint = "backend.server:app"` in pyproject.toml.
- Dependencies from pyproject.toml, requirements.txt or Pipenv. Local: `vercel dev`. Deploy: `vc deploy` (CLI 48.1.8+).
- The FastAPI app becomes a single Vercel Function; `maxDuration` can be set per entrypoint in vercel.json.
- Frontend + FastAPI in one project is possible via Vercel Services.
- Static files can be served from `public/` or via `app.frontend("/", directory="dist")` / StaticFiles mounts.
- Limits (Fluid compute): max duration Hobby 300s (default and max), Pro 300s default, 800s max. Bundle size 250 MB uncompressed, 500 MB for Python. Runs in a single region by default (`iad1`).
- `vercel deploy --temporary` deploys without an account and prints a claim URL (creates a temporary deployment; don't run it without Louis's ok).
- Sources: https://vercel.com/docs/frameworks/backend/fastapi , https://vercel.com/docs/functions/limitations

## Note on cached demo data
Large cached JSON for the offline demo should be served as static files (e.g. `public/`) rather than bundled into a function where possible (the limits page warns that static assets read by server code get packaged into the function).
