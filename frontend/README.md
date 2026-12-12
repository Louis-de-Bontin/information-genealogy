# frontend

**Owner:** Frontend.

**Purpose:** 3D timeline and graph UI. Subscribe to `getPlayback({ investigationId })`. Offline: `contracts/fixtures/demo-claim-frames.ts`.

**Contract:** `contracts/playback-contract.ts`. Types: `src/playback-contract.ts` (re-export).

**Env:** `VITE_CONVEX_URL`. No API secrets in `VITE_*`.

```bash
npm install && npm run dev
```