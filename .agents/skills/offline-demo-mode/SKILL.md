---
name: offline-demo-mode
description: How the cached offline demo works and why it must never break. Use before merging anything that touches the demo path, caching, the graph API, Convex replay, narration, or build config. Also use when asked to add a live call to the demo.
---

# Offline demo mode

The 3-minute presentation runs from cached data with the network off. A live API call during the demo is a failure mode, not a feature. Decision record: `DECISIONS.md` (D1 demo claim, D3 cached JSON, D6 Convex with static fallback, D7 pre-generated narration).

## What "cached mode" means

| Layer | Cached behavior |
|---|---|
| Exa layer | `cache_mode="offline"` reads `data/cache/exa/` only. Never touches the network. |
| AI layer | Grok outputs are cached on disk keyed by a hash of (model, prompt, input). The demo graph is already built. |
| Backend | `GET /graph` serves `data/cache/demo-graph.json` with `mode: "cached"` by default. Live is opt-in. |
| Convex | Replay mode streams the cached graph in timed batches so it builds on screen. |
| Frontend | If Convex is unreachable, it falls back to a timed reveal of the static JSON in `frontend/public/`. |
| Narration | One pre-generated mp3 in `frontend/public/`. No ElevenLabs call at runtime. |

(File names above are the convention. The folder READMEs in `data/`, `backend/` and `frontend/` hold the exact paths. If they disagree, the folder README wins and this skill gets a PR.)

## Invariants (each is a merge blocker)

1. Cached mode needs no API key and no network. Test it with the keys unset and the network off.
2. The cached demo graph validates against `contracts/graph-contract.json` (`graph-contract` skill).
3. `main` always runs the cached demo end to end.
4. No new live call on the demo path. Live calls go behind an explicit flag and a call cap.
5. The cached graph and the raw Exa cache are committed. Regenerate only through the Data and AI roles, and review the diff.
6. Secrets never enter the cache files. Strip request headers before saving.
7. If something is illustrative, `is_example: true` and the UI shows EXAMPLE.

## Check before every merge that touches the demo path

```bash
unset EXA_API_KEY XAI_API_KEY ELEVENLABS_API_KEY
python .agents/skills/graph-contract/validate_graph.py data/cache/demo-graph.json
python pipeline/exa/exa_layer.py "85% of Facebook videos are watched without sound" --mode offline --out /tmp/exa-offline.json
cd frontend && npm run build && npm run preview   # disconnect the network, open the page, run the demo path
```

## Fallback ladder (use in this order)

1. Convex streams the graph live on screen.
2. Frontend timed reveal of the static JSON (Convex down).
3. Screen recording of the full demo, saved outside the repo and on the presenter's laptop.

Rehearse rung 2 and 3 once before the freeze. At the scope freeze (around hour 5) nothing new enters the demo path.
