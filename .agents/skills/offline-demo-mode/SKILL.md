---
name: offline-demo-mode
description: How the cached offline demo works and why it must never break. Use before merging anything that touches the demo path, caching, Convex replay, or build config. Also use when asked to add a live call to the demo.
---

# Offline demo mode

The 3-minute presentation runs from cached playback with the network off. A live Exa/Grok call during the demo is a failure mode. Decision record: `DECISIONS.md` (D13 real playback, D14 local-only, D11 contract).

## What "cached mode" means

| Layer | Cached behavior |
|---|---|
| Exa layer | `cache_mode="offline"` reads `data/cache/exa/` only. Never touches the network. |
| AI / worker | Publishes from cache when integrated; stage replays fixtures. |
| Convex | Optional local path; fallback is fixture frames. |
| Frontend | `demoClaimRealMaterializedFrames` from `demo-claim-real-frames.ts` + `replayFrames()`, or `data/cache/demo-claim-playback.real.json`. Placeholder UI: `demo-claim-frames.ts` / `demo-playback.json`. |

Folder READMEs win on path details.

## Invariants (merge blockers)

1. Cached mode needs no API key and no network for the fallback ladder.
2. `cd contracts && npm run validate` passes (`playback-contract` skill).
3. `main` can run the demo from `demo-claim-real` or `python scripts/research/build_playback.py` passes.
4. No new live call on the demo path without an explicit flag and cap.
5. Secrets never enter cache files.
6. `demo-claim.ts` is EXAMPLE-only; stage uses `demo-claim-real`.

## Check before every merge that touches the demo path

```bash
unset EXA_API_KEY XAI_API_KEY
cd contracts && npm ci && npm run validate
python scripts/research/build_playback.py
```

## Fallback ladder (stage)

1. `demoClaimRealMaterializedFrames` via `replayFrames()` (prefer `buildPublishBatchFrames` pacing).
2. Static `data/cache/demo-claim-playback.real.json`.
3. Screen recording backup.

Live `getPlayback` when Convex + worker are wired locally—not required for the pitch.