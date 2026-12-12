# backend

**Owner:** AI layer / integration (thin cache server).

**Purpose:** Dev fallback: `GET /playback`, `GET /graph` (legacy) serve `data/cache/demo-playback.json`.

Production shape is Convex `getPlayback`. Types live in `contracts/playback-contract.ts`.

```bash
cd backend && pip install -e . && fastapi dev app/main.py
```
