# Information Genealogy: Ancestry of Knowledge

Trace how a claim appeared and changed across sources: earliest observed version, citations, repetition, and corrections. **Demo entry (D12):** [Mario Nawfal X post](https://x.com/MarioNawfal/status/2124677596520518112) on Trump/Nvidia warnings (EXAMPLE fixture until Exa cache lands).

## Quickstart

```bash
cd contracts && npm ci && npm run validate
```

Frontend: import `demoClaimPlayback` from `contracts/fixtures/demo-claim.ts`. Convex: `getPlayback({ investigationId })` returns `InvestigationPlayback`.

Static cache: `data/cache/demo-playback.json`.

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

**Cached fallback:** `replayFrames(demoClaimMaterializedFrames, ...)` or JSON in `data/cache/`.

Team rules: `AGENTS.md`. Contract: `contracts/playback-contract.ts`.
