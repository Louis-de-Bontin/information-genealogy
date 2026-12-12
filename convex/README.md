# convex

**Owner:** Frontend (align schema to `contracts/graph-contract.json`).

**Purpose:** Reactive store and live graph build (`mode: live` / replay). Map Convex `replay` to contract `cached` per `docs/graph-contract.md`.

**Inputs:** Ingest graph JSON or incremental mutations from Frontend.

**Outputs:** Queries subscribed by the React app.

**Run:**

```bash
npx convex dev
```

**Env:** `CONVEX_DEPLOYMENT` (CLI), `VITE_CONVEX_URL` in Frontend.

**Do not touch:** AI or Data folders. Schema changes need Frontend review and contract check.