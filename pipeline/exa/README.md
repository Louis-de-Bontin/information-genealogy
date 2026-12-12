# pipeline/exa

**Owner:** Data engineer (Exa bot: Ezra).

**Purpose:** Query Exa, cache responses, rate limits, Snapshot ledger. Output `contracts/exa_layer_contract.json`.

**Inputs:** `QueryPlan` from AI layer (shape TBD hour 1; see `exa_layer/stubs.py`).

**Outputs:** JSON files under `data/cache/` (e.g. D1 export). Replay with `cache_mode='offline'`.

**Run (once implemented):**

```bash
cd pipeline/exa
pip install -e .
# python -m exa_layer.cli "85% of Facebook videos are watched without sound"
```

**Env:** `EXA_API_KEY` only in this folder. Snapshot calls only here; log every Snapshot in the ledger.

**Do not touch:** `contracts/exa_layer_contract.json` without Data + AI agreement. Frontend and Convex never call Exa directly.