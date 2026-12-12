# Plan: Information Genealogy, Ancestry of Knowledge

Living plan. Owner: Gene (PM). **Contract update (D11/D12, 2026-12-12):** Frontend and Convex use `contracts/playback-contract.ts`. Demo entry is the Mario Nawfal X post (D12). Sections below that mention `graph-contract` or the 85% claim are historical unless updated in a follow-up PR.

Repo: https://github.com/Louis-de-Bontin/information-genealogy. Decisions: `DECISIONS.md`.

## Goal and demo story

Goal: winning 3-minute demo. Live `getPlayback` on stage with cached replay fallback (D12).

**Demo entry:** https://x.com/MarioNawfal/status/2124677596520518112

**Dev fixture:** `contracts/fixtures/demo-claim.ts` (EXAMPLE; one real X node).

## Scope (high level)

IN: InvestigationPlayback, Exa cache, worker publishBatch, 3D timeline UI, Convex subscription, offline frames.

OUT: Grok Bot (D5). X reaction buckets v1 (D11).

See full role table and timeline in git history of this file or `DECISIONS.md` D10/D11.

## Interfaces (current)

| Handoff | Contract |
|---------|----------|
| Data → AI | `contracts/exa_layer_contract.json` |
| Worker → Frontend/Convex | `contracts/playback-contract.ts` + validators |

Convex: `startInvestigation({ input })`, `getPlayback({ investigationId })`, `publishBatch`.

## Status snapshot

Playback contract and fixtures landed on master. Exa D1 cache remains useful research data; stage demo follows D12.