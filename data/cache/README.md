# data/cache

| Path | Purpose |
|------|---------|
| `demo-claim-playback.real.json` | **Stage demo** — real Mario Nawfal investigation (15 nodes). Rebuild: `python scripts/research/build_playback.py` |
| `inputs/mario-nawfal-2124677596520518112.txt` | Full X post text (worker must use; oEmbed truncates) |
| `exa/demo-claim-cache.json` | Ezra's merged Exa cache for the demo claim |
| `exa/corpus-supplement.json` | Extra verified snippets for quote substring checks |
| `demo-playback.json` | EXAMPLE `demoClaimPlayback` placeholder for UI / backend |
| `ai-playback.json` | AI layer output (`python -m ai_layer build`). Same `InvestigationPlayback` shape. |
| `exa/` | Exa offline replay (Data engineer) |
| `grok/` | Grok judge cache (AI layer) |

Source of truth: `contracts/fixtures/demo-claim-real.ts` (demo) and `demo-claim.ts` (placeholder). Regenerate placeholder JSON after fixture edits:

```bash
cd contracts && npx tsx --eval "import { writeFileSync } from 'node:fs'; import { demoClaimPlayback } from './fixtures/demo-claim.ts'; writeFileSync('../data/cache/demo-playback.json', JSON.stringify(demoClaimPlayback, null, 2));"
```

Retired: `demo-graph.json` and `d1-graph.json` (graph-contract v0.1). See `docs/archive/`.
