# Plan: Information Genealogy, Ancestry of Knowledge

Living plan. Owner: Gene (PM). **Contract update (D11/D12, 2026-12-12):** Frontend and Convex use `contracts/playback-contract.ts`. Demo entry is the Mario Nawfal X post (D12). Sections below that mention `graph-contract` or the 85% claim are historical unless updated in a follow-up PR.

Repo: https://github.com/Louis-de-Bontin/information-genealogy. Decisions: `DECISIONS.md`.

## Goal and demo story

Goal: winning 3-minute demo. **Playback replay** on stage (`demo-claim-real`, D13); live `getPlayback` / graph when integrated (D12, D14 local-only).

**Demo entry:** https://x.com/MarioNawfal/status/2124677596520518112

**Demo playback:** `contracts/fixtures/demo-claim-real.ts` + `data/cache/demo-claim-playback.real.json` (15 nodes; verdict `supported` with limits, D13). **UI placeholder:** `contracts/fixtures/demo-claim.ts`. AI prompts: `docs/research/demo-claim-findings.md` (P1–P5). Worker must use `data/cache/inputs/mario-nawfal-2124677596520518112.txt` for the seed post (oEmbed truncates).

## Scope (high level)

IN: InvestigationPlayback, Exa cache, worker publishBatch, 3D timeline UI, Convex subscription, offline frames.

OUT: Grok Bot (D5). X reaction buckets v1 (D11). ElevenLabs, Exa Snapshot API, Vercel hosting (D14).

See full role table and timeline in git history of this file or `DECISIONS.md` D10/D11.

## Interfaces (current)

| Handoff | Contract |
|---------|----------|
| Data → AI | `contracts/exa_layer_contract.json` |
| Worker → Frontend/Convex | `contracts/playback-contract.ts` + validators |

Convex: `startInvestigation({ input })`, `getPlayback({ investigationId })`, `publishBatch`.

## Status snapshot

Playback contract landed on master. Real Mario Nawfal / Alice Huang research cache and playback landed (D13); stage demo replays `demo-claim-playback.real.json`.