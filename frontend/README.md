# Information Genealogy frontend

Vite + React + Three.js viewer for `InvestigationPlayback` (`../contracts/playback-contract.ts`).

## Run

From the repo root, start the API and the UI together:

```bash
npm run dev        # scripts/dev.sh: FastAPI on :8000, Vite on :5173
```

Open http://127.0.0.1:5173. `/status` shows the API health check.

## Modes

| Mode | When | What a search does |
|---|---|---|
| Local pipeline | `VITE_CONVEX_URL` empty | `POST /investigate` on FastAPI: live Exa search, Grok judge, playback returned in one response (1–2 min). Runs are saved in `data/cache/runs/` and listed above the search box. Open one directly with `?run=<id>`. |
| Convex | `VITE_CONVEX_URL` set | `startInvestigation` in Convex, worker `POST /investigations/run`, the UI subscribes to `getPlayback` as batches arrive. |

**Mario Nawfal post (saved research)** is the research-backed cache in `contracts/fixtures/demo-claim-real.ts`.

## Layout

```
src/
  main.tsx            entry: picks Convex or local mode, /status page
  config.ts           VITE_API_URL, VITE_CONVEX_URL
  api/                FastAPI client (http, pipeline, worker)
  app/                App, AppChrome, LocalApp, ConvexApp, LiveInvestigation
  investigation/      InvestigationShell, story, timeline, evidence panel, cases, runCase
  graph/              Three.js scene, layout, styles
  status/             dev status page
  types/playback.ts   re-export of the playback contract
```

## Checks

```bash
npm run build
(cd ../contracts && npm ci && npm run validate)
```
