# pipeline/ai

**Owner:** AI layer.

**Purpose:** Turn a user claim into an Exa query plan. Turn an Exa export into `InvestigationPlayback` for the worker (`publishBatch`) and Convex `getPlayback`.

**Inputs:** User text or URL. Exa JSON per `contracts/exa_layer_contract.json`.

**Outputs:**

| Output | Consumer |
|---|---|
| `QueryPlan` (`query_plan`) | Data engineer runs the calls in production. |
| `InvestigationPlayback` | Frontend, Convex, `GET /playback` |

The stage demo is the Mario Nawfal post in `contracts/fixtures/demo-claim.ts`. `GET /playback` serves that fixture (`data/cache/demo-playback.json`). `python -m ai_layer build` writes the same shape once Data has an Exa export.

```bash
cd pipeline/ai
pip install -e ".[dev]"
pytest

python -m ai_layer plan "https://x.com/MarioNawfal/status/2124677596520518112" --cache-mode offline

python -m ai_layer build ../../data/cache/exa-d1.json -o ../../data/cache/ai-playback.json

python -m ai_layer build ../../data/cache/exa-d1.json --judge grok

python -m ai_layer exa "85% of Facebook videos are watched without sound"
```

**Env:** `XAI_API_KEY` (or `GROK_API_KEY`) only for `--judge grok`. Missing key falls back to the offline judge.

The Mario URL is the one post Exa cannot open that we already know the wording of. The plan searches that claim text and does not ask Exa to fetch x.com. Any other x.com URL returns no calls until the user pastes the text.

## Mock Exa

`exa` plans the claim, reads Exa search results, maps them onto `contracts/exa_layer_contract.json`, and builds playback with the offline judge. The fixture is `ai_layer/fixtures/exa_search_d1.json`, a `POST /search` response for the D1 claim. Each result has `id`, `url`, `title`, `publishedDate`, `author`, `score`, and contents fields `text`, `highlights`, `summary`.

Mock is the default when `EXA_API_KEY` is unset. No socket is opened.

| Want | Set |
|---|---|
| Mock, even if a key is present | `EXA_MODE=mock` or `--mode mock` |
| Live Exa through `exa-py` | `EXA_MODE=live` and `EXA_API_KEY`, or `--mode live` with the key set |

Live mode calls `exa_py.Exa.search` and `get_contents`. Install that path with `python -m pip install -e ".[live]"` from this folder. The pitch demo stays on the fixture. Data still owns live Exa spend and the Snapshot ledger in `pipeline/exa`.

`score` is on the raw fixture because the search API returns it. The mapper drops it. Mentions have no credibility field.

`--exa-out out.json` writes the contract document as well as the playback. `--summary` prints each node to stderr.

## How to test (Exa)

Copy from `pipeline/ai` on branch `ai/test-exa`. macOS ships `python3`, not `python` or `pip`. A Homebrew `pytest` raises `ModuleNotFoundError: No module named 'ai_layer'` because it is not this venv. After `source .venv/bin/activate`, use `python -m pip` and `python -m pytest`.

```bash
cd pipeline/ai
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
```

`.venv/` is gitignored. In a new shell, run `source .venv/bin/activate` again before the commands below.

### Mock, no key

Reads `ai_layer/fixtures/exa_search_d1.json`. Does not call Exa and does not spend credits.

```bash
python -m ai_layer exa "85% of Facebook videos are watched without sound" --mode mock --summary
python -m ai_layer exa "85% of Facebook videos are watched without sound" --mode mock --md
python -m pytest tests/test_exa_mock.py
```

Stderr includes `4 nodes`, `judge=offline`, and one tab-separated line per node: role, title, URL. Digiday is `primary_evidence`.

### Live, spends credits

Each live run does a few Exa searches and spends credits. One run of the claim below did 3 searches, returned 125 mentions, and wrote 40 nodes, 39 edges and 4 milestones in about 9 seconds. Do not rerun it just to look.

Install the SDK once, inside the same venv:

```bash
python -m pip install -e ".[live]"
```

`EXA_API_KEY` lives in the repo root `.env`. Load it without printing it. If `--mode` is omitted while that key is loaded, the client calls Exa.

```bash
set -a
source ../../.env
set +a
python -m ai_layer exa "85% of Facebook videos are watched without sound" --mode live --summary -o /tmp/playback.json --exa-out /tmp/exa.json
```

### Markdown report

`--md` writes a readable report. It works in mock and live mode, and next to `-o` and `--exa-out`. `--md` alone writes `reports/<slug>.md` in the current directory. Pass a path to choose the file. When `--md` is set and `-o` is omitted, the JSON is not printed on stdout.

The report has the claim, mode, date, and judge, then a verdict, the origin page, a timeline table, edges as `A -> cites -> B`, and the Exa searches with mention and dropped counts. A mock example is `examples/exa_mock_report.md`.

This live command spends Exa credits:

```bash
python -m ai_layer exa "Jensen Huang says kids should not learn to code because AI will do the programming" --mode live --md /tmp/jensen.md
```

### What the files contain

Without `--summary`, the command writes JSON and prints one counts line. It does not print the graph.

`/tmp/playback.json` is `InvestigationPlayback`: `nodes`, `edges`, `milestones`, `conclusion`. Each node has `role`, `title`, `url`, and `excerpt`.

`/tmp/exa.json` is the Exa contract document: `searches`, `mentions`, `origin_candidate`. API `score` is not stored on mentions.

`--summary` prints the counts, a role tally, and one node per line on stderr. To print the same lines from a file already on disk:

```bash
python -c 'import json; p=json.load(open("/tmp/playback.json"));
[print(n["role"], n["title"], n["url"], sep="\t") for n in p["nodes"]]'
```

### Offline judge on live data

`--judge` defaults to `offline`. That judge is a fixed rule set, not a model. On the live export above, 38 of 40 nodes were `reports`. `primary_evidence` is the earliest page. `clarifies` is a page the rules read as a debunk. Other roles stay rare.

`--judge grok` asks Grok (`grok-4.7`) to relabel the non-origin nodes. Set `XAI_API_KEY` or `GROK_API_KEY` first. If either name is in `.env`, load that file the same way as `EXA_API_KEY`. If the key is missing, the command warns and keeps the offline labels.

**Do not touch:** `contracts/playback-contract.ts` without Frontend and PM. Do not edit `pipeline/exa`, `frontend`, or `convex`. Live Exa spend stays in `pipeline/exa`. This package calls Exa only through `ai_layer.exa_client`, and that client stays on the fixture unless live mode is set.
