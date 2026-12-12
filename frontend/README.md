# frontend

**Owner:** Frontend (Convex with Cole).

**Purpose:** Claim input, React Flow + dagre provenance graph, detail and summary panels, Vercel deploy. Load graph from Convex, `GET /graph`, or static `public/` JSON.

**Contract:** `contracts/graph-contract.json`. Types: `src/graph-contract.ts`.

**Inputs:** `ProvenanceGraph` JSON.

**Outputs:** Deployed UI; writes user claim to AI layer when live path exists.

**Run (after `npm install` and app scaffold):**

```bash
cd frontend
npm install
npm run dev
```

**Env (client-safe only):** `VITE_CONVEX_URL`, `VITE_API_URL` (backend base). Never put `EXA_API_KEY` or `XAI_API_KEY` here.

**Do not touch:** `convex/` schema owned here but lives in `/convex` at repo root per monorepo layout. Do not change contract field names locally.