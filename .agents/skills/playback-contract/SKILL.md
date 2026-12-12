---
name: playback-contract
description: How to read, produce and validate InvestigationPlayback (contracts/playback-contract.ts) returned by getPlayback and stored on Convex investigations. Use when touching playback JSON, Convex validators, fixtures, or investigation UI.
---

# Playback contract

Single contract for Frontend and Convex. Types: `contracts/playback-contract.ts`. Convex validators: `contracts/playback-validators.ts` (nested `playback` field). Human archive for the retired graph JSON: `docs/archive/README.md`.

## Shape

```
InvestigationPlayback {
  investigation { id, question, claim, status queued|researching|ready|failed, error? },
  nodes[], edges[], milestones[], reaction { status, buckets[] }, conclusion | null
}
```

See the TypeScript file for `SourceNode`, `SourceRelationship`, `TimelineMilestone`, `ReactionTrack`, and enums.

## Semantic rules

1. Every `fromId` / `toId` and milestone `nodeIds` / `edgeIds` must resolve within the same payload.
2. Historical ordering: edges should point from earlier to later when both `at` timestamps exist.
3. `mutated-to` equivalent is the `wording_changed` milestone plus supporting nodes.
4. Origin mapping: `role: primary_evidence` and `earliest_observed` milestone.
5. Independent vs repetition: `reports` + `cites` vs `repeats` + `quotes` / `possible_derivation`.
6. EXAMPLE fixtures: only the Mario Nawfal node is real in `demo-claim.ts`; label placeholder data in UI.

## Validate

```bash
cd contracts && npm ci && npm run validate
```

## Fixtures

| Export | File |
|--------|------|
| `fictionalPlayback` | `contracts/fixtures/riverton.ts` |
| `demoClaimRealPlayback` | `contracts/fixtures/demo-claim-real.ts` (+ JSON `data/cache/demo-claim-playback.real.json`) |
| `demoClaimPlayback` (EXAMPLE UI) | `contracts/fixtures/demo-claim.ts` |
| `demoClaimRealFrames`, `buildDemoClaimRevealFrames`, `replayFrames` | `contracts/fixtures/demo-claim-frames.ts`, `demo-claim-real-frames.ts` |

## Convex

- `startInvestigation({ input })` → investigation id
- `getPlayback({ investigationId })` → `InvestigationPlayback`
- Worker calls `publishBatch` with partial playback updates

## Changing the contract

PR with `playback-contract.ts`, `playback-validators.ts`, fixture updates, `DECISIONS.md`, and Frontend + backend ack.