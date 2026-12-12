# pipeline/ai

**Owner:** AI layer.

**Purpose:** `query_plan(claim)` for Data engineer; `build_graph(exa_output)` producing `contracts/graph-contract.json`. Grok extraction and LLM-as-judge (D4).

**Inputs:** User text; Exa JSON per `contracts/exa_layer_contract.json`.

**Outputs:** Graph JSON in `data/cache/`; consumed by backend, Frontend, Convex.

**Run (once implemented):**

```bash
cd pipeline/ai
pip install -e .
```

**Env:** `XAI_API_KEY` server-side only. Models: grok-4.3 extract, grok-4.7 judge (see `docs/` stack notes).

**Do not touch:** `contracts/graph-contract.json` without Frontend + PM. Do not call Exa from here; pass plans to Data.