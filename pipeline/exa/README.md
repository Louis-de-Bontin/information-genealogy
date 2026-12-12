# pipeline/exa

**Owner:** Data engineer (Exa bot: Ezra).

**Purpose:** Query Exa, cache responses, rate limits. Output `contracts/exa_layer_contract.json`. Exa Snapshot API is out of scope (D14); use published-date search and republication pages.

**Inputs:** `QueryPlan` from AI layer (see `exa_layer/stubs.py`).

**Outputs:** JSON files under `data/cache/exa/`. Replay with `cache_mode='offline'`.

**Run (once implemented):**

```bash
cd pipeline/exa
pip install -e .
```

**Env:** `EXA_API_KEY` only in this folder.

**Do not touch:** `contracts/exa_layer_contract.json` without Data + AI agreement. Frontend and Convex never call Exa directly.

Skill: `.agents/skills/exa-cache/`.