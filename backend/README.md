# backend

**Owner:** AI layer / integration (thin cache server).

**Purpose:** Runs the live pipeline (`pipeline/ai`) for the UI.

| Route | What it does |
|---|---|
| `GET /health` | `exa` (`live` or `missing_key`) and `judge` (`grok` or `offline`). |
| `POST /investigate` | `{input, refresh?}`. Live Exa search, Grok judge and Grok conclusion, returns `{playback, judge, stats, warnings}`. Saved to `data/cache/runs/<id>.json` and reused for the same input unless `refresh` is true. Article URLs are read through Exa contents and Grok extracts the claim. x.com posts are refused (Exa cannot read them). |
| `GET /runs`, `GET /runs/{id}` | Saved runs. |
| `POST /investigations/run` | Convex mode: runs the same pipeline and publishes batches to Convex (`publishBatch`). |
| `GET /playback` | `data/cache/demo-claim-playback.real.json` for `/status`. |

There is no mock fallback: without `EXA_API_KEY` the API answers 503. Without `XAI_API_KEY` the rule-based judge is used. Each fresh run costs Exa credits (about $0.08–0.13) and Grok tokens.

Production shape is Convex `getPlayback`. Types live in `contracts/playback-contract.ts`.

```bash
cd backend && pip install -e . && pip install -e "../pipeline/ai[live]"
fastapi dev app/main.py
```

Env (repo root `.env`, loaded by `app/main.py`): `EXA_API_KEY`, `XAI_API_KEY`, and for Convex mode `CONVEX_URL`, `WORKER_SECRET` (same value as Convex env `WORKER_SECRET`).
