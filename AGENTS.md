# Agent and human rules

Project: Information Genealogy. **Main must stay demo-able** via the real demo playback (`contracts/fixtures/demo-claim-real.ts`, `data/cache/demo-claim-playback.real.json`) and the EXAMPLE placeholder (`contracts/fixtures/demo-claim.ts`, `data/cache/demo-playback.json`) for UI-only work.

## Read order

1. `DECISIONS.md`
2. `docs/plan.md`
3. `contracts/playback-contract.ts` and `contracts/playback-validators.ts`
4. Your folder's `README.md`
5. **Read `.agents/skills/README.md` and load the skills for your role before coding.**

## Folder ownership

| Role | Paths |
|------|-------|
| Frontend | `/frontend`, `/convex` |
| Data engineer | `/pipeline/exa` |
| AI layer | `/pipeline/ai`, investigation worker |
| PM | `/docs`, `/contracts` process, cached demo coordination |

## Contracts

- Frontend and Convex: `contracts/playback-contract.ts` (+ validators).
- Data to AI: `contracts/exa_layer_contract.json`.
- Retired graph JSON: `docs/archive/`.
- Change playback types only in a PR that updates validators, fixtures, and `DECISIONS.md`.

## Git

- Branch prefixes: `fe/`, `data/`, `ai/`, `pm/`, or `cursor/` for agents.
- Before push: `cd contracts && npm run validate`.

## Secrets

- `EXA_API_KEY`: Data only (offline cache refresh; not on stage). Exa Snapshot API is out of scope (D14).
- `XAI_API_KEY`: AI layer, server-side.
- No secrets in `VITE_*`.

## Cached offline mode

- **Demo target:** `demoClaimRealMaterializedFrames` / `data/cache/demo-claim-playback.real.json`. Rebuild: `python scripts/research/build_playback.py`. Mario full text: `data/cache/inputs/mario-nawfal-2124677596520518112.txt`.
- **UI placeholder:** `demoClaimMaterializedFrames` or `data/cache/demo-playback.json`.
- Grok prompt templates (P1–P5) and Exa settings: `docs/research/demo-claim-findings.md`.
- Do not delete fixtures without updating CI and docs.

## Checks

```bash
cd contracts && npm ci && npm run validate
```