# Agent and human rules

Project: Information Genealogy. One monorepo, four parallel roles. **Main must stay demo-able** via `data/cache/demo-graph.json`.

## Read order

1. `DECISIONS.md`
2. `docs/plan.md`
3. `contracts/graph-contract.json` and `contracts/exa_layer_contract.json` (and human docs in `docs/`)
4. Your folder's `README.md`
5. **Read `.agents/skills/README.md` and load the skills for your role before coding.**

## Folder ownership

| Role | Paths |
|------|-------|
| Frontend | `/frontend`, `/convex` |
| Data engineer | `/pipeline/exa` |
| AI layer | `/pipeline/ai`, `/backend` |
| PM | `/docs`, `/scripts`, `/data/cache` coordination, contracts process |

Do not edit another role's code except integration fixes agreed in chat or a PR they review.

## Contracts

- Handoff Data → AI: `contracts/exa_layer_contract.json`
- Handoff AI → Frontend/Convex: `contracts/graph-contract.json`
- Change a contract only in a PR that updates the JSON, human doc, and `DECISIONS.md`, with producer and consumer ack.

## Git

- Branch prefixes: `fe/`, `data/`, `ai/`, `pm/`, or `cursor/` for agents.
- Small PRs. Rebase on `master` often.
- Before push: `python scripts/validate_graph.py` if you touched graph JSON.

## Secrets

- Never commit or paste keys. Use `.env` from `.env.example`.
- `EXA_API_KEY`: Data engineer only. **Snapshot calls only through Data**, always logged.
- `XAI_API_KEY`: AI layer only, server-side.
- `VITE_*`: browser-visible only; no secrets.

## Cached offline mode

- `GET /graph` and static loads must keep working without network.
- Do not delete `data/cache/demo-graph.json` without a replacement that validates.

## Definition of done (per task)

- Stays within role folder (or agreed integration point)
- Graph output passes `scripts/validate_graph.py` when applicable
- No secrets in diff
- README updated if inputs/outputs or run commands change

## Checks

```bash
python scripts/validate_graph.py
```

CI runs the same on `data/cache/*.json`.