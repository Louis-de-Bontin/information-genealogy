# data/cache

| Path | Purpose |
|------|---------|
| `demo-playback.json` | Exported `demoClaimPlayback` for static load / backend fallback |
| `ai-playback.json` | AI layer output (`python -m ai_layer build`). Same `InvestigationPlayback` shape. |
| `exa/` | Exa offline replay (Data engineer) |
| `grok/` | Grok judge cache (AI layer) |

Source of truth for types: `contracts/fixtures/demo-claim.ts`. Regenerate JSON after fixture edits:

```bash
cd contracts && npx tsx --eval "import { writeFileSync } from 'node:fs'; import { demoClaimPlayback } from './fixtures/demo-claim.ts'; writeFileSync('../data/cache/demo-playback.json', JSON.stringify(demoClaimPlayback, null, 2));"
```

Retired: `demo-graph.json` and `d1-graph.json` (graph-contract v0.1). See `docs/archive/`.
