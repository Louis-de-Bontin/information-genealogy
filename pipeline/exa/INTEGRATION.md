# Exa layer integration: genealogy_exa -> team Exa interface

Built and tested offline on 12 Dec 2026. **No live Exa requests** were made: everything runs from the real
cached responses of the earlier "Great Wall of China visible from space claim origin" searches.

## 1. Where to copy the files

Unzip this archive **at the repository root** (the folder that contains `contracts/`, `pipeline/`, `data/`).
Every path below is relative to that root.

| Path in zip | New / modified | Purpose |
|---|---|---|
| `pipeline/exa/exa_layer/adapter.py` | new | Maps QueryPlan roles to genealogy_exa searches and builds the `ExaLayerOutput` |
| `pipeline/exa/exa_layer/cli.py` | new | `python -m exa_layer.cli "<claim>" --mode offline --out out.json` |
| `pipeline/exa/exa_layer/stubs.py` | **modified (team file)** | `gather_mentions` body now delegates to the adapter (diff below) |
| `pipeline/exa/pyproject.toml` | **modified (team file)** | Package list so `pip install -e .` works, plus pytest settings (diff below) |
| `pipeline/exa/genealogy_exa/*.py` (10 files) | new, **vendored unchanged** | Byte-for-byte copy of your genealogy_exa package |
| `pipeline/exa/tests/conftest.py` | new | No-network tripwire, shared paths |
| `pipeline/exa/tests/test_exa_layer_adapter.py` | new | 23 offline integration tests |
| `data/cache/exa/genealogy_exa/*.raw.json`, `*.records.json` (8 files) | new | Real cached Exa responses copied unchanged (3 searches + 1 Snopes /contents re-fetch that the adapter does not use) |
| `data/cache/exa/_output_great_wall_offline.json` | new | Example `ExaLayerOutput` for the Great Wall claim, written by the CLI in offline mode |
| `pipeline/exa/INTEGRATION.md` | new | This file |

Not touched: `contracts/exa_layer_contract.json` (sha256 `f0c21758...4d` before and after), `exa_layer/__init__.py`,
`QueryPlan`, `ExaLayerOutput`, the `fetch` function, `pipeline/exa/README.md`.

The repo already holds another copy of genealogy_exa under `pipeline/exa/info-genealogy/info-genealogy/`. It is identical to
the vendored one; the team can delete that nested copy later so only one is maintained. Team files use CRLF line endings;
the two modified files keep CRLF, new files use LF.

## 2. How it is wired

`stubs.py` says "Data engineer owns implementation", so only the **body** of `gather_mentions` changed. Signatures,
models, `fetch` and `__init__.py` are unchanged, and both `from exa_layer import gather_mentions` and
`from exa_layer.stubs import gather_mentions` work. The import is lazy because `adapter.py` imports `QueryPlan` and
`ExaLayerOutput` from `stubs.py`.

```diff
--- a/pipeline/exa/exa_layer/stubs.py
+++ b/pipeline/exa/exa_layer/stubs.py
@@ -38,7 +38,9 @@
 def gather_mentions(plan: QueryPlan | str, *, cache_mode: str = "normal") -> ExaLayerOutput:
     """Run Exa queries per plan. Data engineer owns implementation."""
-    raise NotImplementedError("Implement in pipeline/exa; use Ezra offline cache for demo")
+    from exa_layer.adapter import build_output  # lazy import: adapter imports this module
+
+    return build_output(plan, cache_mode=cache_mode)
```

```diff
--- a/pipeline/exa/pyproject.toml
+++ b/pipeline/exa/pyproject.toml
@@ -1,3 +1,7 @@
+[build-system]
+requires = ["setuptools>=61"]
+build-backend = "setuptools.build_meta"
+
 [project]
@@ -6,4 +10,16 @@
   "jsonschema>=4.0",
 ]
+
+[project.optional-dependencies]
+test = ["pytest>=7"]
+
+# Two top-level packages live side by side in pipeline/exa (flat layout), so setuptools
+# auto-discovery refuses to guess. List them explicitly.
+[tool.setuptools]
+packages = ["exa_layer", "genealogy_exa"]
+
+[tool.pytest.ini_options]
+testpaths = ["tests"]
+pythonpath = ["."]
```

Why pyproject changed: with `exa_layer/` and `genealogy_exa/` both in `pipeline/exa/`, setuptools' automatic package
discovery stops with "multiple top-level packages". Listing them makes `pip install -e .` install both. The pytest
section makes `pytest` collect only `tests/` (not the nested info-genealogy copy) and find the packages without installing.
Dependencies are unchanged.

## 3. Roles, settings and cache modes

| QueryPlan role | Search id | What runs |
|---|---|---|
| `main` | q1 | genealogy_exa search, no date filter |
| `recent_window` | q2 | same search with `start_published_date = 2023-01-01` |
| `origin_window` | q3 | same search with `end_published_date = 2015-01-01` |
| `synthesis`, `snapshot_search`, `seed` | none | Not run. A warning is added, no data is produced |

All searches use `num_results=5`, `text_max_characters=4000`, `highlights=True`, the settings the real cache was
recorded with. They live in `SearchConfig` in `adapter.py` and can be changed, for example
`build_output(plan, config=SearchConfig(num_results=25, recent_window_start="2026-07-16"))`. Any change means a new cache
key, so offline mode reports a cache miss until a live run fills it. The team docs (`docs/exa-layer.md`) use other windows
for the Facebook demo claim (recent from 2026-07-16, origin = end of the first year with the figure); those are claim-specific,
so the adapter keeps the windows matching your real cache.

| cache_mode | Behaviour |
|---|---|
| `offline` | Cache only. A missing response becomes a `cache_miss: ...` warning; no live call, no made-up results |
| `normal` (stub default) / `cache_first` | Cache first; a miss makes a live call, capped by `SearchConfig.max_live_calls` (5) |
| `live` | Always calls Exa (refresh), same cap |

If **either** the `cache_mode` argument or `plan.cache_mode` is `offline`, the run is offline. This matters because
`gather_mentions(plan)` defaults to `"normal"` even when the plan says offline.

A plain string works too: `gather_mentions("claim text", cache_mode="offline")` wraps it in `QueryPlan(claim_text=...)` and
sets `input.claim_source = "user"` (`"caller"` for a QueryPlan). Only the Great Wall query is in the cache today, so any other
claim in offline mode returns a valid output with 0 searches, 0 mentions and 3 `cache_miss` warnings.

Cache location: `data/cache/exa/genealogy_exa/` (the exa-snapshot skill says offline mode reads only `data/cache/exa/`).
Override with the `EXA_LAYER_CACHE_DIR` environment variable. `searches[].cache_file` is written relative to
`pipeline/exa/`, as the contract describes, so it reads `../../data/cache/exa/genealogy_exa/<key>.raw.json`.

## 4. Install and run (Windows / VS Code, PowerShell)

```powershell
cd pipeline\exa
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[test]"
pytest -q                     # 23 offline tests, no API key needed, no credits used
python -m exa_layer.cli "Great Wall of China visible from space claim origin" --mode offline --out out.json
```

macOS/Linux: `source .venv/bin/activate` instead of the Activate line. To be sure nothing can spend credits, run tests with
the key unset (`Remove-Item Env:EXA_API_KEY` in PowerShell). The tests also fail if anything tries to open a network
connection or call the Exa SDK.

From Python (AI layer):

```python
from exa_layer import gather_mentions, fetch
from exa_layer.stubs import QueryPlan

out = fetch(QueryPlan(claim_text="Great Wall of China visible from space claim origin", cache_mode="offline"))
data = out.model_dump(mode="json")    # matches contracts/exa_layer_contract.json
```

## 5. Validation result

- The Great Wall output (3 searches, 10 distinct mentions, 11 warnings) validates against `contracts/exa_layer_contract.json`
  with `jsonschema.Draft202012Validator` (the draft the contract declares) and against the pydantic `ExaLayerOutput`.
- jsonschema only enforces `format: date-time` / `uri` when optional packages are installed, so the tests check
  those two formats by hand as well.
- The contract's own example also validates the same way, which confirms the schema is being read correctly.
- Tests: 23 passed (`pipeline/exa/tests`). genealogy_exa's own 15 tests still pass in the original project.

## 6. Fields that could not be (fully) filled from existing data

| Contract field | What the output contains | Why |
|---|---|---|
| `origin_candidate` | `null` | The contract defines it as the earliest well-dated mention **containing the claim's figure**. The Great Wall claim has no figure, so the heuristic does not apply. A warning names the earliest observed date (Snopes, 2001-11-11) and says it is not a proven origin. For claims with a figure the heuristic runs and is always labelled `confidence: "heuristic"`. |
| `mentions[].names_origin_domain` | `false` everywhere | Depends on `origin_candidate`. The contract requires a boolean; a warning says false here means "not computed". |
| `mentions[].claim_figure_match` | `null` | The contract says null when the claim has no figure. |
| `mentions[].figures` | `[]` | The real highlights contain no "N%" / "N percent" figures. |
| `mentions[].highlights` / `snippet` | Exa default highlights | genealogy_exa sends `highlights=true`, not `highlights.query = claim, maxCharacters 300` as the contract describes. Some highlights run to several thousand characters. `snippet` is the first one cut to 300 chars. |
| `mentions[].author` | `null` on 4 of 10 | Exa returned no author (Wikipedia, John Howe, Artwaste, Brivience). Kept as null. |
| `mentions[].published_date` | Exa's estimate | The Wikipedia revision URL carries 2002-08-03, which may be the article creation date. Warned. |
| `mentions[].snapshot_version_date`, `is_seed` | `null`, `false` | No Snapshot (not on the plan) and no seed URL input. |
| Page text | not in output | The contract's mention object has no text field (additionalProperties false). The 4,000-char text stays in `*.records.json` next to each `cache_file`. |
| `seed_page` | `null` | Only for URL inputs. The adapter handles claim text only. |
| `searches[].type` | `null` | The cached requests did not set a type. Exa's `resolvedSearchType` ("neural") is in the raw cache. |
| `searches[].http_status` | `200` (inferred) | The cache does not store status codes. genealogy_exa only caches successful responses, since exa-py raises on errors. Warned. |
| `snapshot` | `enabled: false, status: "off"` | Starter plan has no Snapshot. No call was made, so `error:SNAPSHOT_NOT_ON_PLAN` is **not** claimed for this key. |
| `budget.snapshot_trial_left` | omitted (optional) | No Snapshot trial on this plan, so there is no real number. |
| `budget.cost_dollars_original` | 0.021 | Sum of real `costDollars.total` (3 x $0.007). The replay itself cost $0 (`live_calls: 0`). |
| `exa_synthesis` | omitted (optional) | Synthesis is not run, and the team's pydantic `ExaLayerOutput` has no such field. |
| `input.kind` `article_url` / `social_post_url` | not supported | genealogy_exa has no seed-URL flow; inputs are treated as claim text. |

No relationship between sources (who copied whom, which page is the origin) is asserted anywhere. `found_by` and
`rank` only record which search returned a page and at what position.

## 7. Known differences from the team docs

- `mentions[].id` is `m_` + sha1(normalized URL)[:10], with genealogy_exa's `canonicalize_url` as the normalizer. It keeps
  query strings (except tracking params), so Wikipedia `?oldid=` URLs don't collide. docs/exa-layer.md describes dropping
  the query, so ids may differ from Ezra's for URLs that have query strings.
- Cache keys are genealogy_exa's (sha256 of endpoint + exa-py kwargs), not a hash of the HTTP body.
- No Snapshot ledger rows are written, because no Snapshot call is ever made.
- `genealogy_exa/__init__.py` loads a `.env` from the working directory if python-dotenv is installed (unchanged behaviour).
