# convex

**Owner:** Frontend.

**Purpose:** `investigations` documents with nested `playback` per `contracts/playback-validators.ts`. API: `startInvestigation`, `getPlayback`, `publishBatch`.

**Inputs:** Ingest graph JSON or incremental mutations from Frontend.

**Outputs:** Queries subscribed by the React app.

**Run:**

```bash
npx convex dev
```

**Env:** `CONVEX_DEPLOYMENT` (CLI), `VITE_CONVEX_URL` in Frontend.

**Do not touch:** AI or Data folders. Schema changes need Frontend review and contract check.