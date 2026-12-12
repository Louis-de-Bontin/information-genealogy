# contracts

**Owner:** PM for API shape; Frontend owns playback contract with backend; Data still owns `exa_layer_contract.json`.

## Playback contract (single source of truth)

| File | Purpose |
|------|---------|
| `playback-contract.ts` | `InvestigationPlayback` types for `getPlayback` |
| `playback-validators.ts` | Convex `v.object()` validators; store nested `playback` on investigations |
| `playback-contract-check.ts` | Compile-time alignment between types and validators |
| `fixtures/riverton.ts` | Fictional `fictionalPlayback` for UI rehearsal |
| `fixtures/demo-claim.ts` | EXAMPLE Mario Nawfal investigation (`demoClaimPlayback`) |
| `fixtures/demo-claim-frames.ts` | Eight partial frames + `replayFrames()` for offline build animation |

Convex API (D11): `startInvestigation({ input })`, `getPlayback({ investigationId })`, and `publishBatch` for the worker.

Handoff doc: see repo uploads / backend handoff (InvestigationPlayback).

**Validate:**

```bash
cd contracts && npm ci && npm run validate
```

## Exa layer (unchanged)

`exa_layer_contract.json` still governs Data engineer → AI pipeline. Mapping to playback lives in the AI layer, not in this folder.

## Retired

Graph JSON v0.1 is in `docs/archive/`. See `docs/archive/README.md` for field mapping notes.