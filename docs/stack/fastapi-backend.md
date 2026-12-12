# Python FastAPI backend with exa-py: essentials

Verified 12 Dec 2026 against fastapi.tiangolo.com, vercel.com docs, and the installed exa-py 2.30.0 on this box.

## App setup
```bash
pip install "fastapi[standard]" exa-py openai
fastapi dev main.py     # dev server on http://127.0.0.1:8000, docs at /docs
fastapi run             # production
```
```python
from fastapi import FastAPI
app = FastAPI()

@app.get("/")
async def root():
    return {"message": "Hello World"}
```
Source: https://fastapi.tiangolo.com/tutorial/first-steps/

## CORS (frontend on another origin, e.g. Vercel calling the API)
```python
from fastapi.middleware.cors import CORSMiddleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "https://<demo>.vercel.app"],
    allow_methods=["*"],
    allow_headers=["*"],
)
```
- `allow_methods` defaults to `['GET']`, so set it explicitly for POST.
- `['*']` for origins excludes credentialed requests; list origins explicitly if using cookies or Authorization headers.
Source: https://fastapi.tiangolo.com/tutorial/cors/

## Async
- Use `async def` routes when calling libraries that support `await`; use plain `def` for blocking libraries (FastAPI runs them in a threadpool). Do not call blocking network code inside `async def`.
- exa-py 2.30.0 ships `AsyncExa` (with `async def search` and `async def get_contents`), usable with `await` inside `async def` routes. The sync `Exa` client is what Ezra's exa_layer.py uses; in FastAPI call it from a plain `def` route or via a thread.
- The OpenAI SDK used for Grok also has `AsyncOpenAI` (not re-checked today).
Sources: https://fastapi.tiangolo.com/async/ , /home/box/projects/exa/.venv (exa_py/api.py, class AsyncExa)

## Shape for this project
- `GET /graph?claim=...` returns the graph JSON (nodes, edges). For the demo, default to serving the cached JSON from `/data`; only call Exa/Grok live on request.
- Keep API keys server-side in env vars; never ship them to the React app.
- Offline mode: Ezra's layer already supports `cache_mode='offline'` with the key removed.

## Deploy options
- Vercel: yes, FastAPI runs on Vercel Functions (Python runtime). See vercel-deploy.md.
- Local laptop for the demo is also fine given the offline cached plan (judgment).
- FastAPI docs mention FastAPI Cloud and other cloud hosts; not evaluated here. Source: https://fastapi.tiangolo.com/deployment/
