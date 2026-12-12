# backend

**Owner:** AI layer / integration (thin cache server).

**Purpose:** Dev fallback: `GET /playback`, `GET /graph` (legacy) serve `data/cache/demo-playback.json`. Live path: `POST /investigations/run` runs Exa and publishes batches to Convex (`publishBatch`).

Production shape is Convex `getPlayback`. Types live in `contracts/playback-contract.ts`.

```bash
cd backend && pip install -e . && pip install -e "../pipeline/ai[live]"
fastapi dev app/main.py
```

Env (repo root `.env`): `CONVEX_URL`, `WORKER_SECRET` (same value as Convex env `WORKER_SECRET`), `EXA_API_KEY` for live search.
