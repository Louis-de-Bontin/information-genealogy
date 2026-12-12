# Plan: Information Genealogy, Ancestry of Knowledge

Living plan. Owner: Gene (PM). Created 2026-12-12, updated 12:15 ICT for the role split (D10). Repo: https://github.com/Louis-de-Bontin/information-genealogy. Decisions are logged in `DECISIONS.md`. The graph shape is in `graph-contract.md`.

## Goal and demo story

Goal: a winning 3-minute demo from a 1-day build with 4 people. One polished example, one cached path that cannot fail, and a simple live path if time allows.

Demo claim (D1): "85% of Facebook videos are watched without sound".

Demo path, 5 steps:

1. Paste the claim. The screen shows the claim as people repeat it today, for example LinkedIn posts from Aug and Sep 2026.
2. Trace. Nodes appear over time, streamed from Convex, from 2026 back toward 2016. If Convex is not ready, a timed reveal of the static JSON does the same (D6 fallback).
3. Find the origin. The origin node lights up: Digiday, 17 May 2016, "As much as 85 percent of video views happen with the sound off, according to multiple publishers", naming LittleThings and Mic.
4. Show the mutation. A `mutated-to` edge opens a before and after diff: two publishers' own analytics became "85 percent of Facebook videos".
5. Separate evidence from repetition. The summary panel shows independent versus repeated sources, and a 2026 fact-check that traces the figure back to Digiday. The ElevenLabs narration plays (D7).

## Scope

IN:

- One claim, D1, with a fixed set of about 20 to 40 documents.
- Exa search with published-date windows, cached, with offline replay.
- Grok claim extraction and LLM-as-judge for similarity and mutation (D4).
- Graph JSON in the contract shape, served from `/data` or as a static file (D3).
- React Flow and dagre graph, node detail panel with excerpt and diff, summary panel (D2).
- Convex live build of the graph, with static timed reveal as fallback (D6).
- One pre-generated ElevenLabs narration (D7).
- Snapshot version view of 3 to 5 recent pages, only if Louis unlocks Snapshot (D9).

OUT:

- Any claim other than D1, unless D1 data is thin.
- Grok Bot wrapper (D5).
- Embeddings (D4).
- User accounts, credibility scores, general-purpose accuracy claims.
- Live Exa or Grok calls during the presentation.

## Roles

Set by Louis at 12:12 ICT (D10). This replaces the four roles from the brief. Names of the Frontend, Data engineer and AI layer are TBD. The PM is Louis, with Gene.

| # | Role | Owns | Helped by |
|---|---|---|---|
| 1 | Frontend | User input, output formatting, the React Flow graph, panels, Convex for live graph animations, Vercel deploy | Cole (Convex bot) |
| 2 | Data engineer | Exa queries, caching, offline replay, Snapshot spend and ledger | Ezra (Exa bot) |
| 3 | AI layer | Turns the user's claim into a query plan of Exa calls. Turns Exa output into graph-contract JSON: claim extraction, Grok LLM-as-judge similarity and mutation (D4), stance, independence | None assigned |
| 4 | PM | Keeps the team on target, owns the demo: contracts, scope, cached offline demo, ElevenLabs narration (D7), pitch | Gene (PM bot) |

## Interfaces

Two contracts, one per handoff:

| Handoff | Contract | Producer | Consumer |
|---|---|---|---|
| Data engineer to AI layer | Ezra's `/home/box/projects/exa/exa_layer_contract.json` (v0.1): flat `mentions[]`, `origin_candidate`, `timeline`, `snapshot` status | Data engineer | AI layer |
| AI layer to Frontend and Convex | `graph-contract.json` (v0.1): `claim`, `mode`, `nodes`, `edges`, `summary` | AI layer | Frontend, Convex |

- Frontend to AI layer, the other direction: the frontend passes the user's input (claim text or URL) to the AI layer. The AI layer turns it into the query plan that the Data engineer runs. For the cached demo, the input is fixed to D1.
- Query plan shape: not defined yet. Until it is, the query plan is the set of calls in Ezra's layer (main sweep, recent window, origin window, optional synthesis). Owner of the definition: AI layer, agreed with the Data engineer by hour 1.
- Convex: the frontend owns Convex, so Cole's schema must align to `graph-contract.json`. Today it does not. The mismatch list is in `graph-contract.md`, section "Convex mapping": node `kind` values, `replay` versus `cached`, `fromNodeId` and `toNodeId`, `weight`, string `diffNote`, and a fictional seed claim instead of D1. Cole's `CONTRACT.md` (11:54 ICT) still shows the old shape.
- The AI layer writes graph-contract JSON to `/data`. The frontend loads it from Convex, from `GET /graph?claim=...`, or as a static file (D3).

### Gaps in the split, with recommended owners

These are recommendations from Gene. Louis confirms.

| Gap | Recommended owner | Why |
|---|---|---|
| FastAPI glue, `GET /graph?claim=...` (D3) | AI layer | It serves the AI layer's own output from `/data`. The demo can skip it and load the static JSON |
| ElevenLabs narration mp3 (D7) | PM | The PM owns the demo and the pitch script that the narration follows |
| Cached offline demo by hour 6 | PM, accountable. Frontend packages it, AI layer supplies the cached graph JSON, Data engineer supplies the offline Exa cache | The PM owns the demo. Each piece stays with the role that produces it |
| Vercel deploy | Frontend | The frontend is the deployed app |
| Loading graph JSON into Convex (ingest or seed) | Frontend, with Cole | The frontend owns Convex |

## Timeline

Hours count from the build start. Clock times are TBD until Louis gives the start time.

| Hour | Work | Owner | Exit check |
|---|---|---|---|
| 0 to 1 | Agree roles (D10), both contracts and D1. Define the query plan shape. Each role sets up its folder in the repo. | PM, all roles | Both contracts accepted by their producer and consumer |
| 1 to 2 | Data engineer exports the D1 dataset from cache in Ezra's contract shape. Frontend draws the EXAMPLE graph from `graph-contract.md`. AI layer tests the judge on 5 known nodes. Convex loads a seed graph in the contract shape. | Data engineer, Frontend, AI layer | Frontend renders contract JSON. Judge labels the Digiday and TechCrunch pair correctly |
| 2 to 4 | AI layer builds the real D1 graph JSON. Frontend adds detail panel, diff and summary. Convex streams nodes in order. PM writes the narration script. | AI layer, Frontend, PM | Checkpoint 2 at hour 3 |
| 4 to 5 | End-to-end run: input, query plan, Exa output, graph JSON, Convex, screen. Fix contract mismatches only. | All roles, PM checks | Checkpoint 3 at hour 5 |
| 5 | Scope freeze. | PM | Nothing new enters scope |
| 5 to 6 | Cached offline demo: static JSON, narration mp3, Convex replay or timed reveal, all working with the network off. | PM, with Frontend, AI layer, Data engineer | Checkpoint 4 at hour 6 |
| 6 to 8 | Polish the demo path only. Record a screen capture of the demo as a last-resort backup. | PM, Frontend | Demo runs twice in a row without fixes |
| 8 to 9 | Pitch script, rehearsal, timed to 3 minutes. | PM | Two rehearsals at or under 3:00 |

## Integration checkpoints

1. Hour 1: the AI layer reads the D1 export in Ezra's `exa_layer_contract.json` shape, and the EXAMPLE graph in `graph-contract.md` renders in the frontend.
2. Hour 3: the real D1 graph JSON from the AI layer validates against `graph-contract.json` and renders.
3. Hour 5: Convex, aligned to `graph-contract.json`, streams the D1 graph, or the team switches to the timed reveal fallback.
4. Hour 6: the cached demo runs with the network off.

## Risks

| # | Risk | Mitigation |
|---|---|---|
| 1 | Snapshot stays locked (403 on the free plan), which weakens the Exa sponsor story. | Ask Louis now (D9). Pitch the Exa work that already runs: 125 cached mentions, date windows, origin found. Use Snapshot only as a bonus view |
| 2 | The graph gets messy: 125 mentions, 22 undated, unrelated tail results. | Keep 20 to 40 nodes. Drop `claim_figure_match: false`. Put undated and suspect-dated nodes in a side list |
| 3 | Judge noise on paraphrases and mutations. | Fixed document set. Show high-confidence edges. Hand-check the edges the pitch names |
| 4 | Live API failure during the presentation. | Cached offline demo by hour 6, plus a screen recording |
| 5 | Cole's Convex shape differs from `graph-contract.json`, or Convex slips. The frontend owns Convex, so the mismatch is the frontend's to close. | Frontend and Cole align the schema using the mapping in `graph-contract.md` by hour 2. Fall back to the timed reveal at hour 5 |
| 6 | The query plan has no agreed shape, so the AI layer and the Data engineer pass calls ad hoc. | Agree the query plan shape by hour 1, based on Ezra's existing calls |

## Pitch outline, 3 minutes

| Time | Required question | Say | Judging weight |
|---|---|---|---|
| 0:00 to 0:40 | 1. What's the invention and why is it interesting? | Hook: "We traced a viral statistic backward through the internet and found where it actually came from." A provenance graph of origin, spread and mutation that separates independent evidence from repetition. | Creativity 25% |
| 0:40 to 1:10 | 2. What did you validate? | On the 85% claim: origin found at Digiday, 17 May 2016. The mutation shown with quotes. 125 mentions cached. Say plainly whether Snapshot ran. | Feasibility 20%, technical 15% |
| 1:10 to 2:10 | 3. What will the final demo look like? | Run the 5-step demo path live from the cached demo. | Demo appeal 25% |
| 2:10 to 2:40 | 4. What's the biggest remaining risk? | Claim-matching noise outside the chosen example. Say how the fixed set and confidence display limit it. | Feasibility 20% |
| 2:40 to 3:00 | 5. Which sponsor nominations can we target? | Exa: historical mention hunt and date windows, plus Snapshot if unlocked. Convex: live graph build. ElevenLabs: narration. | Sponsor bonus up to 10 |

Usefulness (15%): one sentence on journalists and researchers checking where a statistic came from, placed in question 1 or 3.

## Status

As of 2026-12-12 12:15 ICT.

Done:

- D1 to D8 and D10 decided and logged in `DECISIONS.md`.
- Graph contract v0.1 written, EXAMPLE graph validated against the schema.
- Plan written and updated for Louis's role split (D10).
- Repo created by Louis: https://github.com/Louis-de-Bontin/information-genealogy
- Ezra: Exa layer, 125 cached mentions for D1, offline replay works.
- Cole: local Convex project with replay and a fictional seed. Not yet aligned to `graph-contract.json`.

Blocked:

- D9 Snapshot: Louis has not decided on the Exa top-up. Snapshot returns 403 on the current key.
- Names of the Frontend, Data engineer and AI layer, and the build start time, unknown.
- Owners of the FastAPI glue, the ElevenLabs narration and the cached offline demo not confirmed.

Next 3 moves:

1. Get the 3 names and the start time, and confirm the recommended owners for the gaps above.
2. Have the AI layer produce the real D1 graph JSON from Ezra's cache, with judged stance, clusters, independence and edges.
3. Have the Frontend and Cole align the Convex schema to `graph-contract.json` and load the D1 graph in place of the fictional seed.

Decisions for Louis:

- Top up the Exa account to pay-as-you-go so Snapshot works (D9)? Recommendation: yes, capped by Ezra's ledger, for a version view of 3 to 5 recent pages.
- Confirm the gap owners: FastAPI to the AI layer, ElevenLabs and the cached offline demo to the PM.
