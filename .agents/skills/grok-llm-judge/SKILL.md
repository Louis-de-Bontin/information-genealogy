---
name: grok-llm-judge
description: How the AI layer calls Grok (xAI API) for claim extraction and LLM-as-judge similarity, mutation, stance and independence, with structured outputs. Use when writing or changing prompts, schemas, model choices or caching in pipeline/ai.
---

# Grok as extractor and judge (AI layer)

Facts below come from `docs/stack/xai-grok-api.md` (verified 12 Dec 2026 against docs.x.ai and the live OpenAPI spec). Do not use model names, prices or limits that are not in that sheet. Re-check https://docs.x.ai/developers/models before the final run.

## API

- Base URL `https://api.x.ai/v1`. Main endpoint `POST /v1/responses` (Responses API). `/v1/chat/completions` is marked deprecated.
- Auth header `Authorization: Bearer <key>`, key from env `XAI_API_KEY` (`GROK_API_KEY` also read by the official JS SDK). Server-side only. Never in the frontend, a cache file, a log or chat.
- Python: OpenAI SDK with `base_url="https://api.x.ai/v1"` and `client.responses.parse(model=..., input=[...], text_format=PydanticModel)`, or the official `xai-sdk`.
- Rate limits are per model, RPS and tokens per minute, by spend tier. HTTP 429 means back off exponentially.

## Models (sheet suggestions, test on the demo claim before the freeze)

| Job | Suggested model | Why |
|---|---|---|
| Bulk claim extraction | `grok-4.3` | cheaper, 1M context |
| Similarity and mutation judge | `grok-4.7` | quality matters on the pairs the pitch names |

Prices are in the sheet (per 1M input, cached input and output tokens). Compute cost as tokens times those prices and log it per run. Do not quote a price from memory.

## Embeddings: not planned

The OpenAPI spec lists `POST /v1/embeddings` but the docs have no embeddings page and model names and prices are unverified. Use LLM-as-judge on a fixed set of 20 to 40 documents (decision D4). Revisit only if someone with a key confirms an embedding model.

## Structured output

- Use JSON-schema structured output (`text.format` with `json_schema`, or a Pydantic model through `responses.parse`). Supported keywords include type, enum, const, anyOf, `$ref`/`$defs`, bounds, `required`, `additionalProperties`.
- NOT enforced by the API: `if/then/else`, `uniqueItems`, `multipleOf`, `not`. Check relationship rules in code after parsing.
- Worker output must become `InvestigationPlayback` (`contracts/playback-contract.ts`). Hand-write judge schemas below; never loosen the contract to fit a model output.

## Three small schemas

1. **Extract** (one call per document): `{claims: [{text, quote, figure, attribution}]}`. `quote` must be an exact substring of the page text. Verify that in code and drop claims that fail.
2. **Pair judge** (one call per candidate pair, earlier document first): `{relation: "derived-from"|"mutated-to"|"similar-to"|"unrelated", confidence: 0..1, evidence_quote, diff: {before, after}|null, reason}`. Pairs come from date order and shared figures, not all N squared.
3. **Per-document label**: `{stance, independence: "independent"|"repetition"|"unknown", cites_source_url|null}`. `independent` means the page brings its own data or measurement. `repetition` means it restates or cites an earlier source.

## Prompting rules

- One task per call. Give the schema and the definitions of each label inside the prompt.
- Show the model only the quoted passages, not whole pages, to cut tokens and drift.
- Require an exact quote as evidence for every non-`unrelated` relation. No quote, no edge.
- `mutated-to` means the later text changes the meaning (scope widened, number applied to a larger population, source changed). `derived-from` means a faithful restatement. `similar-to` means related wording with no lineage evidence.
- Direction is always earlier to later by `published_at`. If either date is null, the relation can be `similar-to` at most.
- Keep the demo's known cases as regression tests (see below). Run them after every prompt or model change.
- Temperature: set low, but outputs can still flip between runs. So cache every response.

## Caching

Cache each Grok response on disk keyed by a hash of (model, prompt, input), in `data/cache/grok/`. The demo graph is built once and committed. Offline mode never calls Grok (`offline-demo-mode` skill).

## Prompt templates (demo claim, D12/D13)

Use the P1–P5 Grok prompt templates and worked example in `docs/research/demo-claim-findings.md`. Target output: `data/cache/demo-claim-playback.real.json` / `contracts/fixtures/demo-claim-real.ts`.

## Regression cases for the demo claim (D1 / historical)

Hand-check these before the freeze. The expected labels are the team's reading of the cached Exa highlights, not ground truth:

- Digiday, 17 May 2016 -> Tubefilter, 17 May 2016: `derived-from` (Tubefilter says "A report in Digiday surmises...").
- Digiday -> TechCrunch, 14 Jun 2016: `mutated-to`. Two or three publishers' own view data ("according to multiple publishers", LittleThings and Mic) becomes "fully 85 percent of Facebook videos".
- Digiday -> the 2026 fact-check that names Digiday: `derived-from`, stance `questions_or_debunks`.
- Pages with no date: `similar-to` at most.

## Never

- Never put an API key in a prompt, cache file or commit.
- Never ship judge output you have not run through the contract validator.
- Never present judge confidence as accuracy. It is the model's estimate.
