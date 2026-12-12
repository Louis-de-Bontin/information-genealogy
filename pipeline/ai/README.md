# pipeline/ai

**Owner:** AI layer.

**Purpose:** Turn a user claim into an Exa query plan. Turn an Exa export into `InvestigationPlayback` for the worker (`publishBatch`) and Convex `getPlayback`.

**Inputs:** User text or URL. Exa JSON per `contracts/exa_layer_contract.json`.

**Outputs:**

| Output | Consumer |
|---|---|
| `QueryPlan` (`query_plan`) | Data engineer runs the calls. This package does not call Exa. |
| `InvestigationPlayback` | Frontend, Convex, `GET /playback` |

The stage demo is the Mario Nawfal post in `contracts/fixtures/demo-claim.ts`. `GET /playback` serves that fixture (`data/cache/demo-playback.json`). `python -m ai_layer build` writes the same shape once Data has an Exa export.

```bash
cd pipeline/ai
pip install -e ".[dev]"
pytest

python -m ai_layer plan "https://x.com/MarioNawfal/status/2124677596520518112" --cache-mode offline

python -m ai_layer build ../../data/cache/exa-d1.json -o ../../data/cache/ai-playback.json

python -m ai_layer build ../../data/cache/exa-d1.json --judge grok
```

**Env:** `XAI_API_KEY` (or `GROK_API_KEY`) only for `--judge grok`. Missing key falls back to the offline judge.

The Mario URL is the one post Exa cannot open that we already know the wording of. The plan searches that claim text and does not ask Exa to fetch x.com. Any other x.com URL returns no calls until the user pastes the text.

**Do not touch:** `contracts/playback-contract.ts` without Frontend and PM. Do not call Exa from this package. Do not edit `pipeline/exa`, `frontend`, or `convex`.
