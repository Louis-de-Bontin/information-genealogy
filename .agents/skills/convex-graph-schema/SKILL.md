---
name: convex-graph-schema
description: How the Convex tables and functions map to graph-contract.json, and how the graph streams into React Flow. Use when editing convex/schema.ts, ingest or replay code, or the frontend hooks that read the graph.
---

# Convex graph schema (Frontend role, helped by the Convex bot)

Read the generic Convex skills first (`convex`, `convex-design`, `convex-reviewer`, `convex-deploy-guard`). This skill only adds what is specific to this project.

## Goal

Convex stores the contract graph and streams it, so nodes and edges appear on screen one batch at a time. Convex is not the source of truth. `contracts/graph-contract.json` is. A node or edge that Convex returns must be convertible to a contract node or edge with no guessing.

## Mapping (draft Convex project -> contract)

The first Convex draft predates the contract. Close this gap in the first hours. Mapping from the contract doc:

| Convex draft | Graph contract |
|---|---|
| `runs.mode` `replay` | `mode: "cached"` |
| node `key` | `nodes[].id` |
| node `kind` `origin`, `repeat`, `mutation`, `independent` | does not match contract `kind` (`doc` or `claim`). Store `is_origin` and `independence` instead |
| `claimText`, `firstSeen` | `text`, `published_at` (nullable, ISO datetime) |
| `source.domain` | `source` |
| edge `fromNodeId`, `toNodeId`, `weight` | `source`, `target`, `confidence` |
| edge `diffNote` (string) | `diff.before` and `diff.after` |

Recommended target: keep the contract field names (snake_case is valid in Convex) so ingest is a straight copy and no mapper can drift. Add the missing contract fields: `url`, `title`, `snapshot_as_of`, `excerpt`, `stance`, `cluster_id`, `is_origin`, `independence`, and the summary. Seed with the real demo claim from `data/cache/`, not a fictional one.

## Rules

- Ingest writes in batches (at most 200 per list). `key` makes a batch idempotent. Documents first, then nodes, then edges.
- Page text can exceed what a client needs. Keep full text out of the graph query. Fetch it on node click.
- Queries and mutations get 1 s of code and 16 MiB. A document is at most 1 MiB. Cap node text.
- Index every read path (`by_run_and_...`). No unbounded `.collect()` on growing tables.
- Free plan caps per month (see `convex-expert` skill): 1M function calls, 0.5 GB storage. Every reactive `useQuery` update counts as a call. Demo day load is small, but do not poll.
- Replay mode: `runs.start({mode: "replay"})` schedules the cached batches about 1 s apart so the graph builds in under 10 s on screen. Keep the demo under 15 s of build time.
- The HTTP ingest route needs a bearer token (`INGEST_TOKEN` in Convex env). Never commit it.
- Convex env vars: set with `npx convex env set NAME`, never echo values.
- Production deploys and writes need the PM's yes, naming the deployment (`convex-deploy-guard`).

## Frontend side

- `useQuery(api.graph.get, runId ? {runId} : "skip")` returns `undefined` while loading and `null` for an unknown run.
- Convert Convex rows to React Flow nodes and edges in one memoized function. Run dagre after each batch, not each node.
- If Convex is down or the env var is missing, fall back to the static reveal (`offline-demo-mode`).

## Check before a PR

```bash
cd convex && npx tsc --noEmit && npx convex dev --once
```
