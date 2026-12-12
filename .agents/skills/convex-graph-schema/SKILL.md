---
name: convex-graph-schema
description: How Convex investigations store InvestigationPlayback and stream batches to the 3D timeline UI. Use when editing convex/schema.ts, startInvestigation, getPlayback, publishBatch, or frontend subscriptions.
---

# Convex playback schema (Frontend role, helped by the Convex bot)

Read the generic Convex skills first (`convex`, `convex-design`, `convex-reviewer`, `convex-deploy-guard`). This skill only adds what is specific to this project.

## Goal

One `investigations` document per run with a nested, validated `playback` field matching `contracts/playback-validators.ts`. The frontend subscribes with `getPlayback({ investigationId })` and renders partial results while `investigation.status` is `researching`.

## API (D11)

| Function | Role |
|----------|------|
| `startInvestigation({ input })` | Mutation; returns id promptly |
| `getPlayback({ investigationId })` | Query; reactive `InvestigationPlayback` |
| `publishBatch` | Mutation the worker calls; idempotent batches |

Seed staging UI from `demo-claim-real.ts` and `demoClaimRealMaterializedFrames` (`buildPublishBatchFrames` pacing) when Convex is not wired. Use `demo-claim.ts` only for placeholder UI. Worker batch order: `docs/research/demo-claim-findings.md` §2.9.

## Rules

- Validators must match types (`playback-contract-check.ts` enforces at compile time).
- Publish usable slices: nodes, edges, and milestones referenced together.
- Stable ids across batches and retries.
- X reaction buckets cut for v1: `reaction.status: "unavailable"` is valid while `ready`.
- Page text can be large; keep excerpts in playback, fetch more on node click if needed.
- `INGEST_TOKEN` or worker auth for publish paths; never commit secrets.

## Mapping from retired graph contract

See `docs/archive/README.md`.

## Frontend side

- `useQuery(api.investigations.getPlayback, id ? { investigationId: id } : "skip")`.
- Same historical playhead drives graph and side charts.
- Fall back to `replayFrames(demoClaimMaterializedFrames, ...)` (`offline-demo-mode`).

## Check before a PR

```bash
cd contracts && npm run validate
cd convex && npx tsc --noEmit
```