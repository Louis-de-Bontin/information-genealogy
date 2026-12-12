---
name: graph-contract
description: How to read, produce and validate the provenance graph JSON (graph-contract.json v0.1) that links the AI layer, backend, Convex and the React Flow frontend. Use whenever you touch graph JSON, node or edge fields, the Convex schema, or the graph API.
---

# Graph contract

The graph contract is the source of truth for the handoff AI layer -> Backend, Convex and Frontend. Schema: `contracts/graph-contract.json` (JSON Schema 2020-12). Human doc: `docs/graph-contract.md` (if missing, see `contracts/`). It changes only through a PR that updates the schema, the doc and `DECISIONS.md` together.

## Shape

```
Graph { schema_version "0.1", claim, generated_at, mode "live"|"cached", is_example?, nodes[], edges[], summary }
Node  { id, kind "doc"|"claim", url, source, title, published_at|null, snapshot_as_of|null,
        text, excerpt|null, stance, cluster_id|null, is_origin, independence }
Edge  { id, source, target, type "derived-from"|"similar-to"|"mutated-to", confidence 0..1, evidence|null, diff|null }
Summary { origin_node_id|null, independent_count, repetition_count, key_mutations[{edge_id, description}] }
```

All node fields are required (use `null`, never omit). `additionalProperties` is false everywhere, so extra fields fail validation.

## Rules the schema cannot enforce (check in code)

1. One node is one page stating the claim (`kind: "doc"`). Use `"claim"` only when one page states two or more variants. Claim node ids are the mention id plus a suffix, for example `m_660b034493_c2`.
2. Node ids reuse the Exa mention id (`m_` plus 10 hex), so every node traces back to the Exa cache.
3. Every edge points from the earlier node to the later node. `source` is earlier. If dates conflict or are null, the edge is `similar-to` at most.
4. `diff` is an object with `before` and `after` on `mutated-to` edges and `null` on all others.
5. `published_at: null` means undated or suspect date. Keep it off the timeline. Show in a side list.
6. `stance` is one of `repeats_as_fact`, `questions_or_debunks`, `reports_original`, `unclear`, `null`.
7. Exactly one node has `is_origin: true` and `summary.origin_node_id` points at it (or both are absent/null).
8. `summary.independent_count` and `repetition_count` equal the node counts by `independence`.
9. Every edge endpoint exists in `nodes`. Every `key_mutations[].edge_id` is a `mutated-to` edge.
10. When `is_example` is true, the UI shows an EXAMPLE label. Never ship invented values with `is_example: false`.
11. Drop Exa mentions with `claim_figure_match: false` before building the graph.

## Validate

```bash
python .agents/skills/graph-contract/validate_graph.py data/cache/demo-graph.json
```

The script checks the schema and rules 3, 4, 7, 8, 9. Run it in CI and before every PR that touches graph JSON. Needs `pip install jsonschema`. Use `--contract` to point at another schema file.

## Where each role touches it

| Role | Does |
|---|---|
| AI layer | Produces the JSON. Fills every field. Runs the validator before writing to `data/cache/`. |
| Backend | Serves it unchanged from `GET /graph`. Validates on load, fails loud on mismatch. |
| Frontend and Convex | Consume it. Map to Convex tables with the `convex-graph-schema` skill. Do not rename fields. |
| PM | Approves any contract change. |

## Changing the contract

1. Open a PR with the schema change, the doc change, an updated cached example and a dated `DECISIONS.md` entry.
2. Bump `schema_version` only if a consumer would break. Update the validator const.
3. Tag the producer and every consumer role as reviewers. No merge until each confirms.
