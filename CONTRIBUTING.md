# Contributing (one-day, four humans)

## Flow

1. Pull `master`.
2. Branch: `fe/...`, `data/...`, `ai/...`, `pm/...` (or `cursor/...` for cloud agents).
3. Work only in your owned folders unless fixing an agreed integration bug.
4. Open a small PR early; merge often so `master` stays demo-able.

## Hour 0 to 1

- Accept both contracts.
- Agree query plan shape (AI + Data).

## Integration

- Hour 1: example graph renders; AI can read Exa export shape.
- Hour 5: end-to-end or timed-reveal fallback.
- Hour 6: **scope freeze**; offline cached demo only after that.

## Contract changes

One PR: `playback-contract.ts` + validators + fixtures, or Exa schema + `docs/exa-layer.md`, plus `DECISIONS.md`, ping both roles on the handoff.

## Before merge

```bash
cd contracts && npm ci && npm run validate
```

## Presentation

No live Exa or Grok during the pitch. Replay `demo-claim-playback.real.json` or `demoClaimRealMaterializedFrames`. Optional Convex when wired locally. Graph build time is unknown—demo focuses on playback.