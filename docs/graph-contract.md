# Graph contract v0.1: Claim Engine to Frontend

Schema: `graph-contract.json` (JSON Schema 2020-12). Status: proposed by Gene, 2026-12-12. Freeze with the scope at hour 5.

The Claim Engine turns Ezra's Exa layer output (`/home/box/projects/exa/exa_layer_contract.json`, v0.1) into this graph. The Frontend, the FastAPI `GET /graph?claim=...` route, the static cached JSON and Convex all carry this shape.

## Rules

1. One node is one page stating the claim (`kind: "doc"`). Use `kind: "claim"` only when one page states two or more variants.
2. Every edge points from the earlier node (`source`) to the later node (`target`).
3. `diff` is an object with `before` and `after` on `mutated-to` edges, and `null` on every other edge.
4. `published_at: null` means undated or a suspect date. Keep such nodes off the timeline and show them in a side list.
5. `stance` uses Ezra's enum: `repeats_as_fact`, `questions_or_debunks`, `reports_original`, `unclear`, or `null`.
6. When `is_example` is `true`, the UI shows an EXAMPLE label.

## Field mapping from the Exa layer

| Graph field | Exa layer field | Note |
|---|---|---|
| `claim` | `input.claim_text`, else `input.raw` | |
| `nodes[].id` | `mentions[].id` | Stable across runs, so a node traces back to the Exa cache |
| `nodes[].url`, `source`, `title` | `mentions[].url`, `domain`, `title` | |
| `nodes[].published_at` | `mentions[].published_date` | Set to `null` when `date_quality` is `missing` or `suspect_url_year_mismatch` |
| `nodes[].snapshot_as_of` | `mentions[].snapshot_version_date` | Null until Snapshot works (D9) |
| `nodes[].excerpt` | `mentions[].snippet` or `highlights[]` | |
| `nodes[].text` | Claim Engine, quoted from `highlights[]` | |
| `nodes[].is_origin`, `summary.origin_node_id` | `origin_candidate.mention_id` | Heuristic in the Exa layer, checked by the Claim Engine |
| `nodes[].stance` | `seed_page.stance` for the seed page only | The Claim Engine judges every other node |
| `nodes[].cluster_id`, `independence`, all edges | Claim Engine | Not in the Exa layer |

Drop Exa mentions whose `claim_figure_match` is `false` before building the graph. The tail of a 100-result search holds unrelated pages.

## Convex mapping

Cole's local Convex project (`/home/box/projects/genealogy-convex`) stores the same data in a different shape. Map it as follows when exporting the contract JSON.

| Convex | Graph contract |
|---|---|
| `runs.mode` `replay` | `mode: "cached"` |
| node `key` | `nodes[].id` |
| node `kind` `origin`, `repeat`, `mutation`, `independent` | `is_origin`, `independence`. Convex `kind` does not match contract `kind` (`doc` or `claim`) |
| node `claimText`, `firstSeen` | `text`, `published_at` |
| node `source.domain` | `source` |
| edge `fromNodeId`, `toNodeId`, `weight` | `source`, `target`, `confidence` |
| edge `diffNote` (string) | `diff.before` and `diff.after`, split at ingest |

## EXAMPLE graph

EXAMPLE. The 5 nodes, their URLs, titles, dates, quoted text and excerpts come from Ezra's cached Exa results for the 85% claim (`cache/_demo_output_85pct.json`). Every `stance`, `cluster_id`, `independence` value, every edge, every `confidence` and the summary counts are EXAMPLE DATA assigned by Gene to show the shape. The Claim Engine produces the real values. Edges `e2` and `e3` say so in `evidence`.

```json
{
  "schema_version": "0.1",
  "claim": "85% of Facebook videos are watched without sound",
  "generated_at": "2026-12-12T04:53:00Z",
  "mode": "cached",
  "is_example": true,
  "nodes": [
    {
      "id": "m_660b034493",
      "kind": "doc",
      "url": "https://digiday.com/media/silent-world-facebook-video/",
      "source": "digiday.com",
      "title": "85 percent of Facebook video is watched without sound - Digiday",
      "published_at": "2016-05-17T04:00:25.000Z",
      "snapshot_as_of": null,
      "text": "As much as 85 percent of video views happen with the sound off, according to multiple publishers.",
      "excerpt": "Take, for instance, feel-good site LittleThings ... Eighty-five percent of its viewership is occurring without users turning the sound on. Similarly, millennial news site Mic ... said 85 percent of its 30-second views are without sound.",
      "stance": "reports_original",
      "cluster_id": "c_origin",
      "is_origin": true,
      "independence": "independent"
    },
    {
      "id": "m_8573e3e243",
      "kind": "doc",
      "url": "https://www.tubefilter.com/2016/05/17/85-percent-facebook-video-views-without-volume/",
      "source": "tubefilter.com",
      "title": "Report: 85% Of Facebook's Video Views Are Occurring Without Any ...",
      "published_at": "2016-05-17T19:24:46.000Z",
      "snapshot_as_of": null,
      "text": "A report in Digiday surmises that 85% of Facebook video views today take place without the volume turned on.",
      "excerpt": "A report in Digiday surmises that 85% of Facebook video views today take place without the volume turned on. (Facebook videos autoplay silently within users news feeds, and the company counts a view as just three seconds of watch time.)",
      "stance": "repeats_as_fact",
      "cluster_id": "c_origin",
      "is_origin": false,
      "independence": "repetition"
    },
    {
      "id": "m_1491b774fb",
      "kind": "doc",
      "url": "https://techcrunch.com/2016/06/14/facebook-content-and-brand-strategies-that-win-in-a-silent-auto-play-world/",
      "source": "techcrunch.com",
      "title": "Facebook content and brand strategies that win in a silent autoplay world | TechCrunch",
      "published_at": "2016-06-15T01:00:26.000Z",
      "snapshot_as_of": null,
      "text": "A new study reports the slightly astonishing statistic that fully 85 percent of Facebook videos are played with the audio turned off.",
      "excerpt": null,
      "stance": "repeats_as_fact",
      "cluster_id": "c_mutated_all_facebook",
      "is_origin": false,
      "independence": "repetition"
    },
    {
      "id": "m_30877e1e10",
      "kind": "doc",
      "url": "https://www.magisto.com/reports/videos-without-sound",
      "source": "magisto.com",
      "title": "The New Norm: Viewing Videos Without Sound",
      "published_at": null,
      "snapshot_as_of": null,
      "text": "85% of all Facebook Video Is Watched without Sound",
      "excerpt": "The New Norm: Viewing Videos Without Sound. Report findings at a glance. 85% of all Facebook Video Is Watched without Sound",
      "stance": "repeats_as_fact",
      "cluster_id": "c_mutated_all_facebook",
      "is_origin": false,
      "independence": "repetition"
    },
    {
      "id": "m_d519cd1e76",
      "kind": "doc",
      "url": "https://captiongenerator.co/reports/sound-off-video-statistics",
      "source": "captiongenerator.co",
      "title": "Do 85% of Videos Get Watched Without Sound? The Sound-Off Statistic, Fact-Checked (2026)",
      "published_at": "2026-10-20T00:00:00.000Z",
      "snapshot_as_of": null,
      "text": "No, there is no evidence that 85% of videos are watched without sound.",
      "excerpt": "The figure comes from a May 2016 Digiday article in which a few publishers, mainly Mic and LittleThings, said up to 85% of their own Facebook video views happened with the sound off. It was never a Facebook-wide measurement",
      "stance": "questions_or_debunks",
      "cluster_id": "c_debunk",
      "is_origin": false,
      "independence": "repetition"
    }
  ],
  "edges": [
    {
      "id": "e1",
      "source": "m_660b034493",
      "target": "m_8573e3e243",
      "type": "derived-from",
      "confidence": 0.9,
      "evidence": "Tubefilter, same day: 'A report in Digiday surmises that 85% of Facebook video views today...'",
      "diff": null
    },
    {
      "id": "e2",
      "source": "m_660b034493",
      "target": "m_1491b774fb",
      "type": "mutated-to",
      "confidence": 0.6,
      "evidence": "EXAMPLE DATA: lineage inferred from wording and date, no citation in the cached highlight.",
      "diff": {
        "before": "As much as 85 percent of video views happen with the sound off, according to multiple publishers.",
        "after": "A new study reports ... fully 85 percent of Facebook videos are played with the audio turned off."
      }
    },
    {
      "id": "e3",
      "source": "m_1491b774fb",
      "target": "m_30877e1e10",
      "type": "similar-to",
      "confidence": 0.5,
      "evidence": "EXAMPLE DATA: both state 85% for all Facebook video. Lineage and date order unknown because Magisto has no date.",
      "diff": null
    },
    {
      "id": "e4",
      "source": "m_660b034493",
      "target": "m_d519cd1e76",
      "type": "derived-from",
      "confidence": 0.9,
      "evidence": "Fact-check names the source: 'On May 17, 2016, Digiday published \"85 percent of Facebook video is watched without sound\".'",
      "diff": null
    }
  ],
  "summary": {
    "origin_node_id": "m_660b034493",
    "independent_count": 1,
    "repetition_count": 4,
    "key_mutations": [
      {
        "edge_id": "e2",
        "description": "Two publishers' own analytics ('according to multiple publishers', LittleThings and Mic) became 'fully 85 percent of Facebook videos'. TechCrunch also calls it 'a new study'."
      }
    ]
  }
}
```

## Validate

```bash
cd /home/box/projects/exa && .venv/bin/python - <<'PY'
import json
from jsonschema import Draft202012Validator, FormatChecker
s = json.load(open("/home/box/projects/genealogy/graph-contract.json"))
g = json.load(open("/path/to/graph.json"))
errs = list(Draft202012Validator(s, format_checker=FormatChecker()).iter_errors(g))
print(len(errs), "errors")
for e in errs:
    print(list(e.path), e.message)
PY
```

The schema does not check that edge endpoints exist or that the summary counts match the nodes. Check those in code.
