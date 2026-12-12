# backend

**Owner:** AI layer (thin FastAPI glue per D3 / plan).

**Purpose:** `GET /health`, `GET /graph?claim=...` serving cached graph JSON from `/data/cache` by default.

**Contract:** Response body matches `contracts/graph-contract.json`. Types in `app/models.py`.

**Inputs:** Graph JSON written by the AI layer. Prefers `data/cache/d1-graph.json`, then `data/cache/demo-graph.json`.

**Outputs:** JSON for Frontend or Vercel proxy.

**Run locally:**

```bash
cd backend
pip install -e .
fastapi dev app/main.py
# http://127.0.0.1:8000/graph
```

Env: none required for cached mode. `EXA_API_KEY` and `XAI_API_KEY` belong in pipeline code, not here.

**Do not touch:** CORS allowlist without Frontend. Do not embed secrets.