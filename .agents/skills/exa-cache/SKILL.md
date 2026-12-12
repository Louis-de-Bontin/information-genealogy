---
name: exa-cache
description: Project rules for Exa Search and Contents plus offline cache under data/cache/exa. Use before any Exa call or cache change. Data role owns live calls. Exa Snapshot API is out of scope (D14).
---

# Exa cache: project rules

Verified against exa.ai/docs on 12 Dec 2026. For request shapes read the `build-with-exa` skill (ignore its Snapshot reference doc for this project). Re-check https://exa.ai/docs/llms.txt if behaviour differs.

## Who may spend

- Only the Data role makes live Exa calls. Everyone else reads `data/cache/exa/`.
- Nobody changes the Exa plan without Louis's yes.
- **No Exa Snapshot API** (`snapshotAsOf`) in v1 (`DECISIONS.md` D14). Use published-date search and republication URLs; set playback `snapshotUrl` on nodes when the excerpt came from a republisher.

## API facts

- Search: `POST https://api.exa.ai/search`. `numResults` max 100. Highlights with a `query` return the passage that mentions the claim.
- Contents: `POST /contents` with `urls`. Check `statuses` per URL (x.com often `SOURCE_NOT_AVAILABLE`).
- Types: `auto` (default), `lite` (cache only), `deep` (`additionalQueries`).
- `publishedDate` is often null; never sort undated pages into the timeline.
- Auth: `EXA_API_KEY` in Data folder only.

## Caching rules

1. Save live responses under `data/cache/exa/`, keyed by endpoint plus request body hash.
2. `cache_mode`: `normal`, `offline` (cache only), or live refresh per layer README.
3. AI layer and demo use `offline` in CI and on stage. Missing cache → warning, not a live call.
4. Cap live calls per run when implementing the worker.

## Demo claim cache

- Mario investigation: `data/cache/exa/demo-claim-cache.json`
- Rebuild playback: `python scripts/research/build_playback.py`

## Output

`contracts/exa_layer_contract.json` shape. See `exa-layer-contract` skill. `snapshot_search` / `snapshot_version_date` in schema are unused in v1.

Source: adapted from project Exa notes (12 Dec 2026).