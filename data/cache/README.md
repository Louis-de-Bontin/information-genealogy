# data/cache

**Owner:** PM for demo assets; Data engineer for Exa replay files; AI layer for produced graph JSON.

**Purpose:** Cached artifacts so `mode: cached` and offline demo never break.

| Path | Contract | Producer |
|------|----------|----------|
| `demo-graph.json` | `contracts/graph-contract.json` | AI layer (EXAMPLE scaffold until real D1 graph) |
| `exa/` | `contracts/exa_layer_contract.json` | Data engineer live + offline replay |
| `grok/` | (prompt hash files) | AI layer judge cache |

**Inputs:** Live pipeline outputs written here before presentation.

**Outputs:** Read by `backend` (`GET /graph`), `frontend/public`, Convex ingest.

**Do not touch:** Delete or rename `demo-graph.json` without updating CI and the backend default path.