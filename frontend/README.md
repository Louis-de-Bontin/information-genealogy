# frontend

**Owner:** Frontend.

**Purpose:** 3D timeline and graph UI. Subscribe to `getPlayback({ investigationId })`. Offline: `contracts/fixtures/demo-claim-frames.ts`.

**Contract:** `contracts/playback-contract.ts`. Types: `src/playback-contract.ts` (re-export).

**Env:** Root `.env` / `.env.local` — `VITE_CONVEX_URL`, optional `VITE_API_URL` (default `http://127.0.0.1:8000`). No API secrets in `VITE_*`.

From repo root (starts API, this app, and Convex when wired):

```bash
./scripts/dev.sh
```

Frontend only:

```bash
npm install && npm run dev
```