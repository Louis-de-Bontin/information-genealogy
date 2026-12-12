# pipeline/ai

**Owner:** AI layer.

**Purpose:** Turn a user claim into an Exa query plan for the Data engineer. Turn an Exa export into `graph-contract.json` for the frontend, `GET /graph`, and Convex.

**Inputs:** User text or URL. Exa JSON per `contracts/exa_layer_contract.json`.

**Outputs:**

| Output | Consumer |
|---|---|
| `QueryPlan` (`query_plan`) | Data engineer runs the calls. This package does not call Exa. |
| `data/cache/d1-graph.json` | Frontend, Convex ingest, `GET /graph` |

**Run:**

```bash
cd pipeline/ai
pip install -e ".[dev]"
pytest

# Query plan for Data (D1 cache windows, offline replay)
python -m ai_layer plan "85% of Facebook videos are watched without sound" --cache-mode offline

# Cached demo graph. No network. Pitch path.
python -m ai_layer demo

# Full Exa export, once Data writes it
python -m ai_layer build ../../data/cache/exa-d1.json -o ../../data/cache/d1-graph.json

# Same build, but Grok labels the non-origin nodes
python -m ai_layer build ../../data/cache/exa-d1.json --judge grok
```

**Env:** `XAI_API_KEY` (or `GROK_API_KEY`) only for `--judge grok`. Models: `grok-4.3` extracts the quote, `grok-4.7` judges stance, cluster, and edges (D4). Override with `XAI_EXTRACT_MODEL` and `XAI_JUDGE_MODEL`. The pitch graph is built with `--judge offline`, so the demo does not call Grok.

## Query plan (hour-1 handoff to Data)

`query_plan(claim)` returns JSON. Data already accepts `claim_text`, `roles`, `snapshot_as_of`, and `cache_mode`. Run `calls` in order. Map fields onto Exa like this:

| Plan field | Exa field |
|---|---|
| `calls[].query` | `query` |
| `calls[].search_type` | `type` (`auto`) |
| `calls[].num_results` | `numResults` |
| `calls[].start_published_date` | `startPublishedDate` |
| `calls[].end_published_date` | `endPublishedDate` |
| `highlights_query` | `contents.highlights.query` |
| `calls[].with_synthesis` | Exa `outputSchema` synthesis call |
| `calls[].snapshot_as_of` | Snapshot cutoff. Log it. Do not invent a cutoff. |

Rules:

1. `cache_mode: offline` means replay only. The pitch plan uses that.
2. A `seed` call is `/contents` on the URL. When `query_from` is `seed_claim_core`, the later queries are `seed_page.claim_core`, not the URL.
3. D1 (`85% of Facebook videos are watched without sound`) asks for Ezra's cache shape: main 100, recent window `2026-07-16`, origin window end `2016-12-31`.
4. Any other claim: main 50. `origin_strategy` is `first_year_with_3_figure_hits`: after main, set `endPublishedDate` to 31 Dec of the first year with 3 or more figure hits.
5. Synthesis and Snapshot are off unless the plan includes those roles. An x.com URL returns no calls.
6. Return `exa_layer_contract.json`. The AI layer reads that file and does not import `pipeline/exa`.

## Graph build

`build_graph(exa_export)`:

1. Drops mentions with `claim_figure_match: false`.
2. Keeps at most 40 pages, including the origin and at least one page per year. Undated and suspect dates are capped at 5, and their `published_at` is null.
3. Quotes the claim sentence from the highlights.
4. Labels stance, cluster, independence, and one parent edge per later page.
5. Writes graph-contract JSON. `mutated-to` edges carry `diff`. Every other edge has `diff: null`. Edges run from the earlier page to the later page.

The offline judge is deterministic. On the D1 pages it labels Digiday as the origin (`reports_original`, independent) and the Digiday to TechCrunch edge as `mutated-to`: publishers' own analytics became "a new study" about Facebook videos. Tubefilter, which names Digiday, stays `derived-from`. The 2026 fact-check is `questions_or_debunks`.

`--judge grok` may relabel non-origin nodes. The origin stays the checked Exa `origin_candidate`. A quote that is not in the page text is discarded. A page that names Digiday, LittleThings, Mic, or "multiple publishers" cannot be `mutated-to`. If the key is missing or the call fails, the offline judge is used and the graph still validates.

`python -m ai_layer demo` writes `data/cache/d1-graph.json` from the trimmed example in the Exa contract, plus the TechCrunch sentence recorded in `docs/graph-contract.md`, because that trimmed example omits TechCrunch. When Data's full export includes `m_1491b774fb`, `build` uses the export as-is.

## Convex

The frontend owns Convex. Load `data/cache/d1-graph.json` (or `GET /graph`). Field mapping is in `docs/graph-contract.md` under "Convex mapping": `mode: cached` is Convex `replay`, `nodes[].id` is `key`, `source` / `target` are `fromNodeId` / `toNodeId`, `confidence` is `weight`, and `diff.before` / `diff.after` replace the string `diffNote`.

**Do not touch:** `contracts/graph-contract.json` without Frontend and PM. Do not call Exa from this package. Do not edit `pipeline/exa`, `frontend`, or `convex`.
