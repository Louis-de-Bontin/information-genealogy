# Exa layer for Information Genealogy

> **D14:** Exa Snapshot API is out of scope. Sections about Snapshot below are historical. The Mario demo uses published-date search, republication URLs, and `data/cache/exa/demo-claim-cache.json`.

Written 2026-12-12 (ICT) by Ezra. Everything below comes from real calls cached in `cache/`. Demo claim: **"85% of Facebook videos are watched without sound"** (a zombie stat: Digiday 2016, still repeated in Oct-Dec 2026 posts).

**Big news first:** Snapshot returned **403 SNAPSHOT_NOT_ON_PLAN** on the first call. This key is on the Starter (free) plan, so Snapshot is off and I stopped after 1 attempt, as instructed. Everything else works. Time travel in the demo has to come from normal search with published-date windows until Louis tops up the account (his call, not mine).

## (a) Endpoints and what they give this project

| Endpoint | Use here | Cost | Limits seen / documented |
|---|---|---|---|
| `POST /search` type `auto` | Main mention hunt. Query = claim text. `contents.highlights` with `query` = claim returns the passage that mentions it | $7/1k (10 results), +$1/1k per extra result. 100 results = $0.097 | numResults max 100, no pagination. 0.2 to 1.9 s observed |
| `/search` + `startPublishedDate`/`endPublishedDate` | Timeline slices (origin era vs recent) | same | Filters which pages appear; page content is still today's version |
| `/search` type `deep` + `additionalQueries` | Paraphrases / mutations in one call | $0.012 per call (10 results) | additionalQueries only on deep. Not usable with Snapshot |
| `/search` type `lite` | Cheap, cache-only | $0.004 | No outputSchema. Top 10 nearly equal to auto here |
| `/search` `outputSchema` + `decisions` | Exa-side synthesis: earliest source, claim variants, repetition vs independent verdict | $0.007 total (no extra charge visible) | LLM output over top 10 results. `decisions` is one answer per question for the whole result set, not per page |
| `/contents` `urls` | Seed article or social post: text, date, author, plus `summary.schema` to extract claim and cited sources | $0.002 for text+highlights+summary on 1 page | Check `statuses`. No `outputSchema` on /contents, use `summary: {query, schema}` |
| `/search`/`/contents` + Snapshot | Page as it read at a cutoff | normal rates | **Not on this plan (403)**. Documented: Developer plan = 100 trial requests, 10 results or 1 URL each, cutoff within ~5 months, no deep, no maxAgeHours/livecrawl/subpages |
| `/findSimilar`, `/answer`, monitors, agent runs | Not used. findSimilar is deprecated | | |

No score field, no credibility field. Each result has: `id, url, title, publishedDate, author, highlights` (+ `image` sometimes, `text`/`summary` if asked). `favicon` is in the spec but never came back in our calls.

## (b) Input normalization

| User gives | Send to Exa | Notes |
|---|---|---|
| Claim text | the text as `query` (pasted claim works best, see findings) and as `highlights.query` | If the claim agent has a cleaner one-sentence version, pass it as `claim=` |
| Article URL | `/contents` `{urls:[url], text:{maxCharacters:3000}, summary:{query, schema}}`, then use `claim_core` as the query | Gives seed date, author, cited sources, stance. LLM output, verify |
| Social post URL | same `/contents` call | LinkedIn post: works (text has author, date). **x.com: status error SOURCE_NOT_AVAILABLE (403)**, so ask the user to paste the text |
| Anything unreadable | stop, return `warnings`, ask for pasted text | No claim, no search |

Dedupe results by normalized URL (host without www + path, query dropped): 135 results became 125 distinct pages (hootsuite `?hootPostID=`, mediapost `?edition`, a `stag2.wired.com` staging copy).

## (c) Workflow (what exa_layer.py does)

1. Classify input. URL: 1 `/contents` call ($0.002). Text: skip.
2. **q1 main**: auto, claim, numResults 100 ($0.097). Use 50 ($0.056) for ad hoc user queries.
3. **q2 recent window**: same query, `startPublishedDate=2026-07-16`, 25 results ($0.022). This is the slice Snapshot could cover.
4. **q3 origin window**: `endPublishedDate` = end of the first year that has 3+ results with the claim's figure (2016 here), 10 results ($0.007). Digs up siblings of the origin.
5. **q4 synthesis** (optional flag): outputSchema + decisions, 10 results ($0.007).
6. **Snapshot** (off by default, `snapshot_as_of=`): 1 request per cutoff, 10 results max, ledger row written automatically. A 4-cutoff growth chart costs 4 of the 100 trial requests. Never spend it on q1-q4, only on the final demo cutoffs. A SNAPSHOT_* 403 is recorded in `snapshot.status` and not retried.
7. Merge, dedupe, compute local signals (date_quality, figures, origin_candidate, timeline), package.

Per user query: **3 to 5 normal calls, $0.13 to $0.14** at 100 results (URL input +1 call). About 500 queries fit in $70. Snapshot calls: 0 unless a cutoff is given.
Replay: `gather_mentions(x, cache_mode='offline')` hits the cache only (verified with the key removed from env).

## (d) Findings from real calls

**Pasted claim vs described page** (n02 vs n03, auto, 10 results each, no date filter). Pasted claim returned 8 dated results, all 2016 to 2020, plus 2 undated (the origin cluster). A description ("article that says most social video, around 85 percent, is watched with the sound off, and names or questions the original source") returned 5/10 from 2026 (debunks, caption blogs). Only 3 of 10 URLs overlapped. Takeaway: pasted claim finds the origin cluster, description phrasing finds commentary. Run both if you want both.

Request (n02) and trimmed result:
```json
{"query":"85% of Facebook videos are watched without sound","type":"auto","numResults":10,
 "contents":{"highlights":{"query":"85% of Facebook videos are watched without sound","maxCharacters":500}}}
→ {"requestId":"5ee34bb8...","searchTime":96.3,"costDollars":{"total":0.007},
   "results":[{"id":"https://digiday.com/media/silent-world-facebook-video/","title":"85 percent of Facebook video is watched without sound - Digiday",
   "url":"https://digiday.com/media/silent-world-facebook-video/","publishedDate":"2016-05-17T04:00:25.000Z","author":"Sahil Patel",
   "highlights":["By Sahil Patel • May 17, 2016 • Facebook might be hosting upwards of 8 billion views per day ... As much as 85 percent of video views happen with the sound off, according to mul"],
   "image":"https://digiday.com/wp-content/uploads/sites/3/2016/05/Charlie-Chaplin-Featured.jpg"}]}
```

**auto vs deep** (n04 deep with 3 additionalQueries, $0.012 vs $0.007). Deep surfaced Tubefilter, Marketing Dive, a Digiday autoplay piece and NYT 2017 that auto's top 10 for the same claim missed, so it is the better "find the 2016 wave" call. Auto is fine for the main sweep.

**One big call beats many small ones** (n05: 100 results, $0.097, 0.41 s). Date spread: 2011-2013: 4, 2016: 23, 2017: 14, 2018: 6, 2019: 2, 2020: 5, 2021: 6, 2022: 2, 2023: 2, 2024: 3, 2025: 6, 2026: 5, no date: 22. 57 of 100 highlights contain "85" with % or percent, 9 name Digiday. The 2011 to 2013 results are unrelated noise (a sound-art festival), so filter on `claim_figure_match`.

**Windows** (n06: 2026-07-16 onward, 25 results, $0.022): 25/25 from 2026, including 3 LinkedIn posts repeating the 85% figure, plus debunks (captiongenerator.co, abdullahrajpot.com, clipnovia.io). n07 (before 2017): 10/10 from 2016, all the original coverage wave (Digiday 05-17, Tubefilter 05-17, MediaPost 05-19, TechCrunch 06-15). Same-day clusters like 2016-05-17 show the origin plus its immediate echoes.

**Metadata reliability** (n05, 100 results): author null 43, publishedDate null 22. `publishedDate` is a page-parsed estimate, not a crawl date. One lie: `kenvietblog.blogspot.com/2016/05/...` has publishedDate **2026-11-15** (URL says 2016). The module flags it `suspect_url_year_mismatch`. Day-only dates come as T00:00:00.000Z.

**Highlights vs text.** Highlights with `query` = claim return the passage that mentions it, about 300 to 500 chars, and are included in the search price. Full text needs `text.maxCharacters` (contents $1/1k pages per content type). Use highlights for mention lists, text only for seed pages.

**Seed article via /contents + summary schema** (n09 + live seed test, $0.002). Page: clipnovia.io "85% Watch on Mute? Where the Caption Stat Comes From" (2026-11-01). Extracted: `original_source_cited: "Digiday (Sahil Patel, May 17, 2016)"`, stance `repeats_as_fact` in one run, and in the module run claim_core "The often-repeated claim that 85% of Facebook video views were watched without sound came from reports by a handful of companies about their own videos in 2016, not from platform-wide Facebook data." Gotchas: sources_cited urls are sometimes null and one came back with a case-mangled URL (`silent-world-Facebook-video`), so treat LLM-extracted URLs as hints. The stance field was repeats_as_fact in the first run and questions_or_debunks in the module run for the same page, so do not trust it blindly. Highlights on that page: Digiday says LittleThings and Mic each reported ~85% silent views of their OWN videos, PopSugar gave 50 to 80%, no sample size or method. That is the real mutation: "two publishers' own analytics" became "85% of Facebook videos".

**Status handling** (n09, n12): bad URL gives `{status:error, error:{tag:CRAWL_UNKNOWN_ERROR, httpStatusCode:500}}` with no visible extra cost; x.com/digiday gives `SOURCE_NOT_AVAILABLE` 403; a LinkedIn post URL returns clean text with author and date (2018-05-31).

**Social coverage** (n10, includeDomains linkedin/x/twitter/reddit/facebook/youtube): 9 of 10 LinkedIn (posts and pulse articles, 2016 to 2026), 1 YouTube, 0 X, 0 Reddit. So "social" in this layer mostly means LinkedIn. Includes a different-number variant: a 2018 LinkedIn post attributing "81% mute" to Mary Meeker's 2016 report.

**Exa synthesis** (n11, $0.007): `output.content.earliest_known_source = "Digiday, May 17, 2016"`, 5 claim variants ("85 percent of Facebook video is watched without sound", "fully 85 percent of Facebook videos are played with the audio turned off", ...), `grounding[]` with field-level citations and confidence. `decisions.answers`: origin_is_2016_digiday noul 0.855; independent_data choice "repetition" (p 0.78, independent 0.05, mixed 0.17). Nice free signal for the "repetition vs independent" slide, but it is model opinion over 10 results, so label it as such.

**Snapshot** (s1): request below returned 403 and nothing else. Real behavior (cutoff vs today text, does publishedDate change) was NOT observed.
```json
POST /search {"query":"85% of Facebook videos are watched without sound","type":"auto","numResults":10,
  "contents":{"snapshotAsOf":"2026-10-25T00:00:00Z","highlights":{"query":"...","maxCharacters":300}}}
→ 403 {"requestId":"94a285c7...","tag":"SNAPSHOT_NOT_ON_PLAN","error":"Your current free plan doesn't include Exa Snapshot. Top up your account to upgrade to pay-as-you-go and get a Snapshot trial of 100 requests, covering snapshots from the last 5 months. ..."}
```
Ledger row written. Trial left: 100 (rejected requests should not count, unverified).

## Credibility: what Exa gives vs what we compute

Exa gives: domain (from url), author (57% filled), publishedDate (78% filled, estimate), page title, highlights. It gives NO score, NO rank score, NO source-quality field. We compute: domain type tables, author present/absent, date quality, whether the page names the origin (`names_origin_domain`), whether it carries the claim figure, same-day clusters (copy waves), and independence (do two pages cite the same upstream). Independence is the claim agent's job; the contract hands it `highlights` and `seed_page.sources_cited`.

## (e) Limits and gotchas

- Snapshot off on this key (free plan). Even on Developer: only ~5 months back, so the 2016 origin can never be snapshotted. The 2026 spread can.
- The origin is findable with normal search (published date + highlights). Snapshot adds "what did this page say then", not "what existed then" (pages are filtered by stored version, ranking uses current signals).
- No pagination: max 100 per call, so use windows to go deeper.
- publishedDate nulls and bad dates (see above). Never sort undated pages into the timeline.
- Unrelated results leak in at the tail of large result sets. Filter by `claim_figure_match` or rank.
- LLM fields (summary schema, outputSchema, decisions) can be wrong or flip between runs. Keep the `provenance` map attached.
- x.com posts cannot be fetched. Reddit and X barely show up in search.
- `costDollars.total` is an estimate, not an invoice.

## Files

- `exa_layer.py` (module + CLI), `exa_layer_contract.json` (JSON Schema 2020-12 + 1 example from real data, 9 of 125 mentions), `build_contract.py` (regenerates the contract), `probe.py` (probe helper)
- Full real output for the demo claim: `cache/_demo_output_85pct.json` (125 mentions, validates against the schema)
- Seed-URL test output: `cache/_test_seed_url_output.json`
- All raw responses: `cache/*.json`, call log `cache/_calls.jsonl`, ledger `snapshot-ledger.md`
