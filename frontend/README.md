# Information Genealogy frontend

The Three.js investigation viewer runs from local data. It needs no API keys or Convex deployment.

```bash
cd frontend
npm ci
npm run dev
```

Open the localhost URL printed by Vite. Select **Replay story** to start at the earliest dated source. **Mario Nawfal post** uses the research-backed cache. **Riverton transit** uses fictional data to demonstrate a retraction and reaction bars.

To start the frontend and FastAPI together, run `./scripts/dev.sh` from the repository root. Visit `/status` on the frontend for the API health check and playback status.

The frontend consumes `InvestigationPlayback` from `../contracts/playback-contract.ts`. Live Convex integration is on pause while the team connects and tests the offline workflow. The current UI loads cached cases directly. [Frontend review brief](REVIEW.md)

```bash
npm run build
(cd ../contracts && npm ci && npm run validate)
```
