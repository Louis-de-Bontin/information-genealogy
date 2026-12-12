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
2. Historical ordering: edges should point from earlier to later when both `at` timestamps exist (`toId` not later than `fromId` when dated).
3. `wording_changed` milestones: `at` = **max** `node.at` among dated `nodeIds` (the event that changed the story). `earliest_observed`: **min** `node.at`.
4. Origin mapping: `role: primary_evidence` and `earliest_observed` milestone.
5. **Evidence limits (demo claim):** NYT and ABC report briefing accounts from **unnamed** sources—that supports what was reported, not two independent proofs of the underlying allegation. `reports` (ABC) vs `repeats` (NYT relays). Say limits in `conclusion.summary` and `unresolved`.
6. Mario seed post: full text from `data/cache/inputs/mario-nawfal-2124677596520518112.txt` in `node.excerpt`; NYT link from post is inferred (Exa cannot read x.com).
7. Republication: when excerpt came from a republisher, set `node.snapshotUrl` (and `edges[].evidence.url`) to the page that holds the quote; canonical `url` may stay the primary outlet.
8. `snapshotAt` / `snapshotUrl` = archived/republished capture (D14)—**not** Exa Snapshot API.
9. `conclusion` is `null` until the final publish batch; then `ready`.
10. EXAMPLE `demo-claim.ts` is placeholder UI only; stage uses `demo-claim-real`.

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
| `buildPublishBatchFrames`, `buildDemoClaimRevealFrames`, `replayFrames` | `contracts/fixtures/demo-claim-frames.ts` |
| `demoClaimRealMaterializedFrames` | `demo-claim-real-frames.ts` |

## Convex

- `startInvestigation({ input })` → investigation id
- `getPlayback({ investigationId })` → `InvestigationPlayback`
- Worker calls `publishBatch` with partial playback updates

## Changing the contract

PR with `playback-contract.ts`, `playback-validators.ts`, fixture updates, `DECISIONS.md`, and Frontend + backend ack.