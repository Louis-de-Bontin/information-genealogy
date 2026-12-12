# data/cache

**Owner:** PM for demo assets; Data engineer for Exa replay files; AI layer for produced graph JSON.

**Purpose:** Cached artifacts so `mode: cached` and offline demo never break.

| Artifact | Contract | Producer |
|----------|----------|----------|
| `example-graph.json` | `contracts/graph-contract.json` | Scaffold (EXAMPLE); replace with real D1 graph |
| Future: Exa exports | `contracts/exa_layer_contract.json` | Data engineer |

**Inputs:** Live pipeline outputs written here before presentation.

**Outputs:** Read by `backend` (`GET /graph`), `frontend` static load, Convex ingest.

**Do not touch:** Delete or rename `example-graph.json` without updating CI and the backend default path.