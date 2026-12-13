# Decision log

Project: Information Genealogy, Ancestry of Knowledge. Owner of this log: Gene (PM). Add one entry per decision. Never rewrite a past entry. Supersede it with a new dated entry.

Entry format: decision, why, owner, revisit trigger.

## 2026-12-12

### D1. Demo claim: "85% of Facebook videos are watched without sound"

- Decision: build the demo on this claim. Origin is Digiday, 17 May 2016. The mutation: two publishers' own analytics (LittleThings and Mic) became "85% of Facebook videos".
- Why: Ezra already researched it, the mutation is clear, and the stat is recognizable.
- Owner: Gene.
- Backup claim: none picked. Ezra proposes one only if the D1 data turns out thin.
- Tension: the Grok chat advised a recent claim inside the 5-month Snapshot window. The 2016 origin is outside that window, but normal search finds it (Ezra, exa-layer.md).
- Revisit trigger: fewer than 20 usable dated mentions after filtering, or the mutation cannot be shown with quoted text.

### D2. Graph UI: React Flow with dagre layout

- Decision: `@xyflow/react` with `@dagrejs/dagre`, `rankdir: 'LR'`.
- Why: nodes are React components, so claim cards and diffs are plain JSX, and dagre gives a left-to-right lineage layout (stack/graph-frontend.md).
- Owner: Frontend / Viz.
- Revisit trigger: dagre layout unreadable with 20 or more nodes at hour 4.

### D3. Backend: thin FastAPI plus static cached JSON

- Decision: FastAPI with `GET /graph?claim=...`. By default it serves cached JSON from `/data`. The Vercel frontend can also load a static cached graph JSON.
- Why: the demo then needs no live API call, and static files avoid function packaging limits (stack/vercel-deploy.md).
- Owner: PM / Integration, with Claim Engine.
- Revisit trigger: Convex (D6) serves the demo graph end to end, which makes FastAPI optional.

### D4. Similarity and mutation: Grok LLM-as-judge

- Decision: Grok as judge with structured output over a fixed set of about 20 to 40 documents. No embeddings.
- Why: stack/xai-grok-api.md says the OpenAPI spec lists `POST /v1/embeddings` (example model id `"v1"`), but the docs have no embeddings page, the embedding doc URLs return 404, and model names, quality and price are unverified. The sheet says not to plan on xAI embeddings until someone with a key confirms them. No price is published in the sheet.
- Judge model: grok-4.7, $2.00 input and $6.00 output per 1M tokens (stack/xai-grok-api.md). Extraction: grok-4.3, $1.25 input and $2.50 output per 1M tokens. Both are the sheet's suggestions, to test on D1 before freeze.
- Owner: Claim Engine.
- Revisit trigger: the judge mislabels the known D1 mutations, or someone with an xAI key confirms embedding models and prices.

### D5. Grok Bot wrapper: cut

- Decision: out of scope. Stretch only after freeze if every checkpoint is green.
- Why: it adds no judging weight that the graph does not already earn, and it costs build time.
- Owner: Gene.
- Revisit trigger: hour 6 checkpoint green, including the cached offline demo.

### D6. Convex: yes

- Decision: store nodes and edges in Convex and stream them so the graph builds live on screen.
- Why: demo appeal (25%) and the Convex sponsor bonus.
- Owner: Cole (Convex expert bot), with Frontend / Viz.
- Fallback: static JSON replay with a timed reveal in the frontend.
- Note: Cole's local project `/home/box/projects/genealogy-convex` already has a schema, a replay scheduler and seed data. Its seed is a fictional claim, and its node shape differs from the graph contract (see graph-contract.md, Convex mapping).
- Revisit trigger: graph not streaming from Convex by hour 5.

### D7. ElevenLabs: yes, one pre-generated narration

- Decision: one narration mp3 of about 30 s for the cached demo, generated ahead of time, no live call.
- Why: ElevenLabs sponsor bonus at low cost and no demo risk.
- Owner: PM / Integration.
- Revisit trigger: no ElevenLabs key available by hour 6.

### D8. Decision log and plan location

- Decision: decisions live in `DECISIONS.md` in the project. The plan lives in `plan.md`.
- Why: both are plain files next to the code, with no extra tool.
- Owner: Gene.
- Revisit trigger: the team picks another shared tool.

### D9. Snapshot: OPEN, needs Louis

- Status: open. The current Exa key is on the free plan, and Snapshot returns 403 SNAPSHOT_NOT_ON_PLAN (Ezra, 2026-12-12 11:30 ICT). Pay-as-you-go unlocks Snapshot with 100 trial requests and a window of about 5 months.
- Recommendation: Louis tops up with the team's Exa credit. Ezra's ledger caps the spend. Use Snapshot for a "how this page read on date X" view of 3 to 5 key recent pages, because the 2016 origin is outside the window.
- Without Snapshot: the timeline uses published-date search only.
- Owner: Louis.
- Revisit trigger: Louis decides, or hour 5 passes with no decision. After hour 5, plan without Snapshot.

### D10. Team roles and repo

- Decision: Louis's role split replaces the four roles in the brief. 1. Frontend: user input, output formatting, Convex for live graph animations, supported by Cole. 2. Data engineer: Exa queries, caching, Snapshot spend, supported by Ezra. 3. AI layer: turns the user's claim into a query plan of Exa calls, and turns Exa output into graph-contract JSON (extraction, Grok judge, stance, independence). 4. PM: keeps the team on target and owns the demo, Louis with Gene.
- Contracts: Data engineer to AI layer is Ezra's `exa_layer_contract.json`. AI layer to Frontend and Convex is `graph-contract.json`. The frontend owns Convex, so Cole's schema must align to `graph-contract.json`.
- Repo: https://github.com/Louis-de-Bontin/information-genealogy, created by Louis. Recorded only, not touched.
- Why: Louis set the split. Naming one contract per handoff lets the roles build in parallel.
- Owner: Louis.
- Open: the split does not name owners for the FastAPI glue (D3), the ElevenLabs narration (D7) or the cached offline demo. Gene recommends the AI layer for FastAPI, and the PM for the narration and the cached demo.
- Revisit trigger: a handoff fails at a checkpoint because no role owns it.

### D11. Single contract: InvestigationPlayback (frontend playback)

- Decision: adopt `contracts/playback-contract.ts` as the only Frontend and Convex API shape. Retire `graph-contract.json` v0.1 to `docs/archive/`. Convex stores one nested `playback` field validated with `contracts/playback-validators.ts`.
- API: `startInvestigation({ input })`, `getPlayback({ investigationId })`, and `publishBatch` for the worker.
- X reaction buckets cut for v1: investigations may finish with `reaction.status: "unavailable"`.
- Why: frontend handoff doc locks the visualization contract; fake fixtures unblock parallel build.
- Owner: Louis (frontend contract), Gene (log).
- Revisit trigger: Convex or backend cannot validate nested playback without schema changes both roles accept.

### D12. Demo claim: Mario Nawfal X post (replaces D1 for demo)

- Decision: demo entry is https://x.com/MarioNawfal/status/2124677596520518112 (2026-11-23). EXAMPLE fixture in `contracts/fixtures/demo-claim.ts` for placeholder UI. **Stage:** replay real playback (D13), not live investigation latency.
- Why: Louis's call; aligns with current events narrative and X as entry point.
- Owner: Louis.
- Note: D1 (85% Facebook) remains historical context for Exa cache research; not the stage demo.
- Revisit trigger: fixture cannot be built to ten usable nodes without inventing real-outlet quotes.

### D13. Real demo research playback (2026-12-12)

- Decision: stage demo replays the real investigation at `data/cache/demo-claim-playback.real.json` (15 nodes, 12 edges, 9 milestones). Fixture: `contracts/fixtures/demo-claim-real.ts`. Conclusion assessment: **supported**, with limits in the summary (anonymous sourcing; Trump declined to comment on the briefings). NYT and ABC report the twice-briefed account from their own unnamed sources; relays mutate wording (`intervene` → `refused`, etc.).
- Why: Ezra's Exa cache and Gene's playback build from quoted substrings; Louis's go to merge research to master.
- Owner: Gene (research doc), Ezra (cache), Louis (merge rule).
- Revisit trigger: `python scripts/research/build_playback.py` fails quote checks after cache edits, or ABC/NYT sourcing is retracted.

### D16. Investigation matching before Exa (2026-12-13)

- Decision: before any Exa call, match new input against ready investigations. URL hit: normalized `nodeUrls` index. Claim: canonical tokens plus search index prefilter, then one Grok extract-model JSON classify (`same` | `variant` | `unrelated`). Same opens the existing graph with no new research. Variant extends the **same** Convex investigation via `publishBatch` revisions; `investigations.extensions[]` logs each variant input and `mutationSummary`. Optional `evidence.mutationSummary` on playback edges documents what changed (e.g. `10% -> 15%`). URL normalization covers scheme, www, trailing slash, tracking params, and twitter.com/x.com. `MATCHING_ENABLED` defaults on; matcher errors or >5s timeout start a fresh trace. Local mode scans saved runs under `data/cache/runs/`.
- Why: product reuse after the hackathon; avoids paying twice for the same lineage and makes percent mutations visible on one graph.
- Owner: Gene.
- Revisit trigger: false positives block research, or variant merges exceed Convex publish size limits.

### D15. Dev Exa record/replay and per-run call cap (2026-12-13)

- Decision: dev runs use Exa record/replay by default with a hard per-run call cap; live Exa only via `EXA_MODE=live`.
- Why: Exa search is billed per call and credits are limited.
- Owner: Gene.
- Revisit trigger: Exa billing model changes or the team needs uncapped live search in local dev again.

### D14. Out of scope: ElevenLabs, Exa Snapshot API, Vercel hosting (2026-12-12)

- Decision: demo runs **locally** only. No ElevenLabs narration, no Exa `snapshotAsOf` spend, no Vercel deploy path. Supersedes the active use of D7 (ElevenLabs) and D9 (Snapshot upgrade). D7 and D9 entries remain as historical context.
- Note: `nodes.snapshotAt` / `snapshotUrl` on `InvestigationPlayback` mean **archived or republished capture URL** when the excerpt was read somewhere other than canonical `url`—not the Exa Snapshot API.
- Why: team scope; stage focuses on **playback replay** (D13) while the 3D graph may build asynchronously.
- Owner: Louis.
- Revisit trigger: deliberate sponsor or hosting requirement with a new decision entry.
