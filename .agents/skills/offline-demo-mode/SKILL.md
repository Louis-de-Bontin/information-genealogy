---
name: offline-demo-mode
description: How the cached offline demo works and why it must never break. Use before merging anything that touches the demo path, caching, Convex replay, narration, or build config. Also use when asked to add a live call to the demo.
---

# Offline demo mode

The 3-minute presentation runs from cached data with the network off. A live API call during the demo is a failure mode, not a feature. Decision record: `DECISIONS.md` (D12 demo claim, D3/D6 fallbacks, D7 narration, D11 playback contract).

## What "cached mode" means

| Layer | Cached behavior |
|---|---|
| Exa layer | `cache_mode="offline"` reads `data/cache/exa/` only. Never touches the network. |
| AI / worker | Publishes from cache; demo investigation replayed from fixtures. |
| Convex | Preferred live path; fallback is fixture frames. |
| Frontend | `demoClaimRealMaterializedFrames` from `contracts/fixtures/demo-claim-real-frames.ts` + `replayFrames()`, or static `data/cache/demo-claim-playback.real.json`. Placeholder UI: `demo-claim-frames.ts` / `data/cache/demo-playback.json`. |
| Narration | One pre-generated mp3 in `frontend/public/`. No ElevenLabs call at runtime. |

Folder READMEs win on path details.

## Invariants (merge blockers)

1. Cached mode needs no API key and no network for the fallback ladder.
2. `cd contracts && npm run validate` passes (`playback-contract` skill).
3. `main` can run the demo from `demo-claim-real` fixtures or `data/cache/demo-claim-playback.real.json` (`python scripts/research/build_playback.py` must pass).
4. No new live call on the demo path without an explicit flag and cap.
5. Secrets never enter cache files.
6. Placeholder fixture nodes stay labeled; only Mario Nawfal node is real in `demo-claim.ts`.

## Check before every merge that touches the demo path

```bash
unset EXA_API_KEY XAI_API_KEY ELEVENLABS_API_KEY
cd contracts && npm ci && npm run validate
```

## Fallback ladder

1. Live `getPlayback` on stage (Louis, D12).
2. Cached replay via `demoClaimRealMaterializedFrames` (rebuild checks: `python scripts/research/build_playback.py`).
3. Screen recording backup.