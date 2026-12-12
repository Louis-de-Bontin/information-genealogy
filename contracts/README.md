# contracts

**Owner:** PM (changes only with producer and consumer agreement).

**Purpose:** Pin JSON Schema for the two role handoffs. Do not edit without a PR that updates `DECISIONS.md` and notifies both sides.

| File | Handoff |
|------|---------|
| `graph-contract.json` | AI layer → Frontend, Convex, `GET /graph` |
| `exa_layer_contract.json` | Data engineer → AI layer |

Human docs: `docs/graph-contract.md`, `docs/exa-layer.md`.

**Validate graph output:**

```bash
python3 scripts/validate_graph.py
# or: python3 .agents/skills/graph-contract/validate_graph.py data/cache/demo-graph.json
```

**Do not touch:** Schema contents without cross-team review. Copy downstream types from here; do not fork field names.