---
name: exa-layer-contract
description: Shape of the Data role output (exa_layer_contract.json v0.1) that the AI layer consumes, and how its fields map into graph nodes. Use when reading Exa layer output, building nodes from mentions, or changing the Data to AI handoff.
---

# Exa layer contract (Data role -> AI layer)

Schema: `contracts/exa_layer_contract.json` (v0.1, JSON Schema 2020-12 plus one real example). Producer: Data role (`pipeline/exa/`). Consumer: AI layer (`pipeline/ai/`). Call `gather_mentions(input, claim=None, cache_mode="offline")` to get it. CLI: `python pipeline/exa/exa_layer.py "<claim>" --mode offline --out out.json`.

## Top-level fields

`schema_version`, `generated_at`, `input` (kind, raw, claim_text, claim_source), `seed_page`, `searches[]` (roles: seed, main, recent_window, origin_window, synthesis; `snapshot_search` unused in v1/D14), `snapshot` block (unused in v1), `mentions[]`, `origin_candidate`, `timeline`, `exa_synthesis`, `budget`, `warnings`, `provenance`.

## Mention fields

`id` (m_ + 10 hex, sha1 of the normalized URL), `url`, `domain`, `platform`, `title`, `author`, `published_date`, `date_quality` (`ok`, `missing`, `suspect_url_year_mismatch`), `highlights[]`, `snippet`, `found_by[]`, `rank`, `snapshot_version_date` (unused in v1), `is_seed`, `figures[]`, `claim_figure_match`, `names_origin_domain`.

Mentions are flat, one per distinct URL, sorted by date with undated last. Nulls mean Exa returned nothing. Nothing is guessed.

## Rules for the AI layer

1. Credibility is not in this data. Exa gives no score. Compute signals downstream and label them as computed.
2. `origin_candidate` is a heuristic (earliest well-dated mention with the claim figure). Check it, do not trust it.
3. `exa_synthesis` and `seed_page.stance` are LLM output and can flip between runs. Use as hints only.
4. Drop mentions with `claim_figure_match === false`. Put `missing` and `suspect` dates in the side list (`published_at: null`).
5. Mapping into playback nodes is owned by the AI layer. See `docs/archive/README.md` for retired graph fields; output target is `InvestigationPlayback` (`playback-contract` skill).

## Demo claim cache (D13)

- Merged cache: `data/cache/exa/demo-claim-cache.json`. Quote corpus supplements (when highlights are split across rows): `data/cache/exa/corpus-supplement.json`. Optional raw Exa JSON: `data/cache/exa/raw/*.json`.
- **Exa search type:** use `auto` (the old `neural` type was removed). Do not send boolean `OR` query strings; rephrase as natural language (see `docs/research/demo-claim-findings.md`).
- **nytimes.com:** Exa `text` / `highlights` truncate around ~1000 characters (paywall). Use syndicated republications (e.g. The Nightly, Inquirer) for verbatim NYT wording.
- **Dates:** when `date_quality` is `suspect_*` or otherwise unreliable, map to `at: null` in playback nodes.
- Seed X post: full text in `data/cache/inputs/mario-nawfal-2124677596520518112.txt` (oEmbed misses the TWICE sentence).

## Changing it

Same rule as every contract: PR with schema, doc and `DECISIONS.md` entry. Ask the AI layer owner to review before merge.
