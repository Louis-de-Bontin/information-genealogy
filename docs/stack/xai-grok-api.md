# xAI Grok API cheat sheet (Claim Engine)

Verified 12 Dec 2026 against docs.grok.com (docs.x.ai now redirects there) and the live OpenAPI spec at https://api.x.ai/api-docs/openapi.json. Nothing was called with a key.

## Endpoint and auth
- Base URL: `https://api.x.ai/v1`. Main endpoint: `POST https://api.x.ai/v1/responses` (Responses API). `/v1/chat/completions` still exists but the docs mark it "deprecated and delivers strictly worse performance than the Responses API".
- Auth: `Authorization: Bearer $XAI_API_KEY`. Keys are created at console.x.ai (API Keys page). The account must be loaded with credits.
- The official JS SDK reads `XAI_API_KEY` or `GROK_API_KEY` (`XAI_API_KEY` wins if both are set).
- On this box: XAI_API_KEY not set, GROK_API_KEY not set (checked 12 Dec 2026).
- Sources: https://docs.x.ai/developers/quickstart , https://docs.x.ai/developers/sdk/typescript , https://docs.x.ai/developers/model-capabilities/legacy/chat-completions

## Current text models (models page, 12 Dec 2026)
| Model | Context | Input /1M | Cached input /1M | Output /1M | Tier 0 limits (RPS / TPM) |
|---|---|---|---|---|---|
| grok-4.7 | 500k | $2.00 | $0.50 | $6.00 | 150 / 50M |
| grok-4.6 | 500k | $2.00 | $0.50 | $6.00 | 150 / 50M |
| grok-4.5 | 500k | $2.00 | $0.30 | $6.00 | 150 / 50M |
| grok-4.3 | 1M | $1.25 | $0.20 | $2.50 | 37 / 10M |
| grok-4.20-0309-reasoning | 1M | $1.25 | $0.20 | $2.50 | 37 / 10M |
| grok-4.20-0309-non-reasoning | 1M | $1.25 | $0.20 | $2.50 | 37 / 10M |
| grok-4.20-multi-agent-0309 | 1M | $1.25 | $0.20 | $2.50 | 9 / 2.5M |

Prices are for prompts under 200k tokens; at or above 200k the long-context rows double. Docs: "For everything else, including code, use Grok 4.7. It is the most capable model we've built." Grok 4.7 knowledge cutoff: May 2026.
Retired 15 May 2026 and redirected to grok-4.3: grok-4-1-fast-*, grok-4-fast-*, grok-4-0709, grok-code-fast-1, grok-3.
Suggestion for this project (judgment, not from docs): grok-4.3 with low or no reasoning for bulk claim extraction (cheap, 1M context); grok-4.7 for the similarity / mutation judge where quality matters. Test both on the demo example before freezing.
Sources: https://docs.x.ai/developers/models , https://docs.x.ai/developers/pricing , https://docs.x.ai/developers/rate-limits , https://docs.x.ai/developers/migration/may-15-retirement

## Rate limits
- Per model, two limits: requests per second (RPS) and tokens per minute (TPM). RPS is derived from RPM / 48, minimum 2.
- Tiers by cumulative spend since 1 Jan 2026: Tier 0 $0, Tier 1 $50, Tier 2 $250, Tier 3 $1,000, Tier 4 $5,000.
- Over the limit returns HTTP 429; use exponential backoff. Prompt, completion, reasoning and cached tokens all count toward TPM.
- Source: https://docs.x.ai/developers/rate-limits

## Structured outputs (JSON schema)
- Responses API: `text.format = {"type": "json_schema", "name": "...", "schema": {...}}`. Also `json_object` (any valid JSON) and `text`.
- "When using supported schema features, the response is guaranteed to match your schema."
- Enforced keywords include type, enum, const, anyOf/oneOf/allOf, $ref/$defs (recursive ok), string lengths/pattern/format, number bounds, object properties/required/additionalProperties, array items/minItems/maxItems. Not enforced: uniqueItems, multipleOf, not, if/then/else.
- `additionalProperties` defaults to false for objects that declare properties.
- Rejected with 400: empty enum/anyOf, pattern with backreferences, `\p{}` or `\b`, recursive $ref through `definitions` (use `$defs`).
- Tool call arguments always strictly follow the tool's input schema (strict is implicitly true).
- Schemas can come from Pydantic (Python) or Zod (JS).
- Source: https://docs.x.ai/developers/model-capabilities/text/structured-outputs

Python (OpenAI SDK pointed at xAI):
```python
import os
from openai import OpenAI
from pydantic import BaseModel

class Claim(BaseModel):
    text: str
    quote: str
    stance: str  # or an Enum

class Claims(BaseModel):
    claims: list[Claim]

client = OpenAI(api_key=os.getenv("XAI_API_KEY"), base_url="https://api.x.ai/v1")
resp = client.responses.parse(model="grok-4.3", input=[
    {"role": "system", "content": "Extract every discrete factual claim from the page text, with the exact quote."},
    {"role": "user", "content": page_text},
], text_format=Claims)
claims = resp.output_parsed
```

Python (official xai-sdk):
```python
from xai_sdk import Client
from xai_sdk.chat import system, user
client = Client(api_key=os.getenv("XAI_API_KEY"))
chat = client.chat.create(model="grok-4.3")
chat.append(system("Extract claims."))
chat.append(user(page_text))
response, claims = chat.parse(Claims)
```

JS (OpenAI SDK or @grok/sdk):
```javascript
import OpenAI from "openai";
import { zodTextFormat } from "openai/helpers/zod";
const client = new OpenAI({ apiKey: process.env.XAI_API_KEY, baseURL: "https://api.x.ai/v1" });
const resp = await client.responses.parse({ model: "grok-4.3", input: [...], text: { format: zodTextFormat(ClaimsSchema, "claims") } });
const claims = resp.output_parsed;
```
```javascript
import { Grok } from "@grok/sdk";           // npm install @grok/sdk ; Node 22.13+ ; ESM ; experimental pre-1.0
const client = new Grok();
const r = await client.responses.create({ model: "grok-4.3", input: "...", text: { format: { type: "json_schema", name: "claims", schema: {...} } } });
const data = r.toJson();                      // or r.toJson(zodSchema) to validate
```
Sources: structured-outputs page above, https://docs.x.ai/developers/sdk/typescript/structured-outputs

## Function calling
- Define tools as `{type: "function", name, description, parameters (JSON schema)}`, pass `tools` to `responses.create`. The model returns output items with `type == "function_call"`; run them locally and send back `{type: "function_call_output", call_id, output}`, optionally with `previous_response_id`.
- With streaming, a function call arrives whole in one chunk.
- Relevance here: a Grok Bot / orchestrator wrapper could call a `build_provenance_graph` tool. Not needed for plain extraction; structured outputs are simpler there.
- Source: https://docs.x.ai/developers/tools/function-calling

## Embeddings
- The live OpenAPI spec lists `POST /v1/embeddings` ("Create an embedding vector representation corresponding to the input text") and `GET /v1/embedding-models`. Request fields: `input` (string or list, max 128 items per list), `model`, `encoding_format` (float or base64), `dimensions`, `user`. Example model id: `"v1"`.
- BUT the docs index (llms.txt) has no embeddings page, and the embeddings doc URLs return 404. So current embedding model names, quality and pricing are unverified. `/v1/embedding-models` needs a key (401 without), and no key is on the box.
- PM takeaway: do not plan on xAI embeddings until someone with a key confirms them. LLM-as-judge with structured output is the documented path for similarity.
- Source: https://api.x.ai/api-docs/openapi.json (paths /v1/embeddings, /v1/embedding-models)

## Other pricing notes
- Server-side tools cost extra per call (web_search $5 / 1k calls). Not needed if Exa supplies the pages.
- Batch API: 20% off for the listed text models, but "most completing within 24 hours", so not useful in a 1-day hackathon.
- Source: https://docs.x.ai/developers/pricing

## SDKs
- Python: `pip install openai` with `base_url="https://api.x.ai/v1"`, or `pip install xai-sdk` (official, gRPC).
- JS/TS: `npm install openai` with `baseURL`, `npm install @grok/sdk` (official, experimental), or `npm install ai @ai-sdk/xai zod` (Vercel AI SDK; calls the Responses API).
- Keep keys server-side only; @grok/sdk blocks browser use by default.
