# Information Genealogy: Ancestry of Knowledge

Trace a claim backward through the web: origin, spread, mutation, and what is independent evidence versus repetition. Hackathon demo claim: **85% of Facebook videos are watched without sound**.

## Quickstart

```bash
pip install jsonschema
python scripts/validate_graph.py

cd backend && pip install -e . && fastapi dev app/main.py
# GET http://127.0.0.1:8000/graph
```

Frontend and Convex: see `frontend/README.md` and `convex/README.md`. The demo serves `data/cache/d1-graph.json` (AI layer). `demo-graph.json` stays as the EXAMPLE scaffold.

## Data flow

```mermaid
flowchart LR
  claim[User claim] --> ai_plan[AI query plan]
  ai_plan --> exa[Exa layer]
  exa --> ai_graph[AI graph JSON]
  ai_graph --> api[GET /graph or static file]
  ai_graph --> convex[Convex]
  convex --> ui[React Flow UI]
  api --> ui
  cache[(data/cache)] --> api
  cache --> ui
```

**Cached path (demo default):** skip live Exa/Grok; load `data/cache/demo-graph.json` via backend or static file. Must work offline at hour 6.

Team rules: `AGENTS.md`. Plan: `docs/plan.md`. Decisions: `DECISIONS.md`.