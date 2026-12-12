# Information Genealogy: Ancestry of Knowledge

Trace how a claim appeared and changed across sources: earliest observed version, citations, repetition, and corrections. **Demo entry (D12/D13):** [Mario Nawfal X post](https://x.com/MarioNawfal/status/2124677596520518112) on Trump/Nvidia warnings — real playback in `data/cache/demo-claim-playback.real.json` (rebuild with `python scripts/research/build_playback.py`). EXAMPLE UI fixture: `contracts/fixtures/demo-claim.ts`.

## Quickstart

Run everything locally (FastAPI, Vite UI, Convex when configured) and open the browser:

```bash
./scripts/dev.sh
```

Contract check:

```bash
cd contracts && npm ci && npm run validate
```

Frontend: import `demoClaimRealPlayback` from `contracts/fixtures/demo-claim-real.ts` (or `demoClaimPlayback` for placeholder UI). Convex: `getPlayback({ investigationId })` returns `InvestigationPlayback`.

Static caches: `data/cache/demo-claim-playback.real.json` (demo), `data/cache/demo-playback.json` (placeholder). Research write-up: `docs/research/demo-claim-findings.md`.

## Data flow

```mermaid
flowchart LR
  input[Claim URL or text] --> start[startInvestigation]
  start --> worker[Exa + Grok worker]
  worker --> publish[publishBatch]
  publish --> convex[(Convex playback)]
  convex --> ui[3D timeline UI]
  fixtures[contracts/fixtures] --> ui
```

**Stage replay:** `replayFrames(demoClaimRealMaterializedFrames, ...)` or `data/cache/demo-claim-playback.real.json`. Placeholder: `demoClaimMaterializedFrames` / `demo-playback.json`. Local dev only (D14).

Team rules: `AGENTS.md`. Contract: `contracts/playback-contract.ts`.
