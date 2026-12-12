# Agent and human rules

Project: Information Genealogy. **Main must stay demo-able** via `contracts/fixtures/demo-claim.ts` and `data/cache/demo-playback.json`.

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

- `EXA_API_KEY`: Data only. Snapshot only through Data, logged in `docs/snapshot-ledger.md`.
- `XAI_API_KEY`: AI layer, server-side.
- No secrets in `VITE_*`.

## Cached offline mode

- Fallback: `demoClaimMaterializedFrames` or `data/cache/demo-playback.json`.
- Do not delete fixtures without updating CI and docs.

## Checks

```bash
cd contracts && npm ci && npm run validate
```