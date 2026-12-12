---
name: exa-snapshot
description: Project rules for Exa Search, Contents and Snapshot (snapshotAsOf). Use before any Exa call, cache change or Snapshot spend. Data role owns it. Covers plan limits, cost, caching and the Snapshot ledger.
---

# Exa and Snapshot: project rules

Verified against exa.ai/docs on 12 Dec 2026. For full request shapes read the `build-with-exa` skill (official, includes `references/snapshot.md`). Re-check https://exa.ai/docs/llms.txt if behaviour differs.

## Who may spend

- Only the Data role (and the Exa bot working for it) makes live Exa calls. Everyone else reads the cache.
- Snapshot calls only through the Data role, each logged in `docs/snapshot-ledger.md` (time, query, cutoff, result count, trials left). The Exa layer writes the row automatically. Never edit rows by hand.
- Nobody tops up credits or changes the Exa plan without Louis's yes.

## API facts

- Search: `POST https://api.exa.ai/search`. `numResults` max 100, no pagination. Content options go under `contents`. Highlights with a `query` return the passage that mentions the claim.
- Contents: `POST /contents` with `urls` and options at the top level. Check `statuses` per URL.
- Types: `auto` (default), `lite` (cache only), `deep` (`additionalQueries` for paraphrases). Write queries as a description of the ideal page, or paste the claim itself. A pasted claim finds the origin cluster. A description finds commentary and debunks.
- Cost per 1k requests (10 results): lite $4, auto $7, deep $12. Extra results $1 per 1k each. Contents $1 per 1k pages per content type. One 100-result auto search is about $0.097.
- `publishedDate` is a page-parsed estimate and null for about 1 in 5 results. Never sort undated pages into the timeline. Flag a date whose year disagrees with a `/YYYY/` URL segment.
- Auth: header `x-api-key`. Key from env `EXA_API_KEY` only.

## Snapshot

- `snapshotAsOf` pins a page to the newest stored version at or before the cutoff. Search: `contents.snapshotAsOf`. Contents: top-level `snapshotAsOf`.
- Plans: free Starter gets 403 `SNAPSHOT_NOT_ON_PLAN`. Pay-as-you-go gets 100 trial requests total, each up to 10 search results or 1 contents URL. The cutoff must be within about the last 5 months. Credits do not lift the cap. Beyond that needs sales.
- Do not combine with `deep`, `livecrawl`, `maxAgeHours` or `subpages`.
- Published-date filters choose which pages appear. They still return today's text. Only Snapshot returns the old text.
- The 2016 origin of the demo claim is outside the window. Snapshot can only show the 2026 spread (for example how a recent page read on a given date).
- Status at last check: the team key is on the free plan, Snapshot returns 403. Do not plan the demo around it (see `DECISIONS.md` D9).
- A `SNAPSHOT_*` 403 is recorded once and not retried.

## Caching rules

1. Every live response is saved under `data/cache/exa/`, keyed by a hash of endpoint plus request body.
2. `cache_mode`: `cache_first` (default), `offline` (cache only, never touches the network), `live` (refresh).
3. The AI layer and the backend call the Exa layer in `offline` mode in CI and in the demo. A missing request becomes a warning, not a live call.
4. Spend the 100 Snapshot trials only on the final demo cutoffs. Never on exploration.
5. Cap live calls per run (`max_live_calls`).

## Output

The Exa layer returns `exa_layer_contract.json` shape. See the `exa-layer-contract` skill.

Source: adapted from the project's Exa notes (Exa bot notes, 12 Dec 2026) and exa.ai/docs.
