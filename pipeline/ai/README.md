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

Live mode is a stub around `exa_py.Exa.search` and `get_contents`. Install the SDK only for that path: `pip install exa-py`. The pitch demo stays on the fixture. Data still owns live Exa spend and the Snapshot ledger in `pipeline/exa`.

`score` is on the raw fixture because the search API returns it. The mapper drops it. Mentions have no credibility field.

`--exa-out out.json` writes the contract document as well as the playback.

**Do not touch:** `contracts/playback-contract.ts` without Frontend and PM. Do not edit `pipeline/exa`, `frontend`, or `convex`. Live Exa spend stays in `pipeline/exa`. This package calls Exa only through `ai_layer.exa_client`, and that client stays on the fixture unless live mode is set.
