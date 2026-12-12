#!/usr/bin/env python3
"""Build data/cache/demo-claim-playback.real.json from the Exa and web caches.

Exa excerpts and quotes are checked against cached text. Web entries are
editorial summaries with linked sources and publisher correction notices.
Run from repo root: python scripts/research/build_playback.py
"""
import json, sys, os, datetime as dt
from pathlib import Path

_SCRIPT_DIR = Path(__file__).resolve().parent
_REPO_ROOT = _SCRIPT_DIR.parents[1]
sys.path.insert(0, str(_SCRIPT_DIR / "_src"))
from urlcorpus import build, norm, CACHE_PATH, MARIO_INPUT

by = build()
cache = json.load(open(CACHE_PATH, encoding="utf-8"))
rows = {r["url"]: r for r in cache["rows"]}

def ms(iso):
    return int(dt.datetime.fromisoformat(iso.replace("Z", "+00:00")).timestamp() * 1000)

U = {
 "nyt_oct29": "https://www.nytimes.com/2026/10/29/us/politics/nvidia-china-jensen-huang-trump.html",
 "qz": "https://qz.com/nvidia-ceo-associate-chinese-intelligence-asset-trump-briefed-102926",
 "nyt_nov10": "https://www.nytimes.com/2026/11/10/us/politics/trump-china-trip-nvidia.html",
 "nymag": "https://nymag.com/intelligencer/article/trump-was-twice-warned-about-jensen-huangs-spy-lover.html",
 "narativ": "https://www.narativ.org/p/1113-huang",
 "abc": "https://www.goodmorningamerica.com/news/story/trump-mind-jensen-huang-reinstated-nvidia-ceo-138174468",
 "nyt_nov22": "https://www.nytimes.com/2026/11/22/us/politics/alice-huang-china-spy-agency-nvidia.html",
 "vinnews": "https://vinnews.com/2026/11/22/nyt-u-s-tracked-alice-huangs-contacts-with-chinese-spy-agency-during-nvidia-scandal/",
 "mlq": "https://mlq.ai/news/alice-huang-was-in-touch-with-a-chinese-intelligence-officer-from-spring-2025-until-this-fall-nyt-reports/",
 "nightly": "https://thenightly.com.au/world/usa/new-york-times-us-intelligence-tracked-alice-huangs-contacts-during-her-affair-with-nvidia-boss-c-23199544",
 "mario": "https://x.com/MarioNawfal/status/2124677596520518112",
 "archynewsy": "https://www.archynewsy.com/alice-huang-contacted-chinese-intelligence-officer-for-over-a-year-nyt-reports/",
 "tv10": "https://tv10.news/news/tech/127606/alice-huang-contact-chinese-intelligence/",
 "gomcgill": "https://gomcgill.com/trump-declines-to-address-report-about-briefings-on-alleged-china-spy-links",
 "yahoo": "https://www.yahoo.com/news/politics/article/trump-says-jensen-huangs-nvidia-return-is-not-a-national-security-risk-why-are-others-concerned-172651151.html",
 "inquirer": "https://www.inquirer.com/news/nation-world/trump-nvidia-jensen-huang-affair-chinese-spy-rubio-trip-china-20261110.html",
}
# The seed post is not fetchable by Exa; use the cached X API export for quote checks.
_mario_raw = MARIO_INPUT.read_text(encoding="utf-8").strip()
MARIO_SENTENCE = norm(_mario_raw.replace("\n\n", " ").replace("\n", " "))
MARIO_AT = "2026-11-23T01:33:08Z"

problems = []
def check(key, text):
    """Assert text appears in cached Exa text for U[key]. Returns text."""
    u = U[key]
    t = by.get(u)
    if t is None: problems.append(f"no cached text for {key}"); return text
    if norm(text) not in t: problems.append(f"NOT IN CACHE [{key}]: {text[:90]}")
    return text

NYT_CLAIM = cache["nyt_source"]["claim_sentences_from_republications"]
def date_of(key):
    r = rows[U[key]]
    return r["publishedDate"], r["date_quality"]

def node(id, key, title, publisher, stype, role, excerpt, at_iso=None, suspect_null=False):
    iso, q = date_of(key) if at_iso is None else (at_iso, "ok")
    at, basis = ms(iso), "published"
    if q != "ok" and suspect_null:
        at, basis = None, "unknown"
    return {"id": id, "url": U[key], "title": title, "publisher": publisher, "sourceType": stype,
            "role": role, "at": at, "dateBasis": basis, "excerpt": excerpt}

nodes = [
 node("nyt-oct29", "nyt_oct29", "Nvidia Chief, Jensen Huang, Is Seen as Target of Chinese Spy Plot", "The New York Times", "news", "primary_evidence",
      check("nyt_oct29", "President Trump was briefed and took no action.")),
 node("qz-oct29", "qz", "Nvidia CEO's associate identified as Chinese intelligence asset", "Quartz", "news", "repeats",
      check("qz", "President Donald Trump was briefed on the findings roughly a year ago and chose not to act on them, according to The Times.")),
 node("nyt-nov10", "nyt_nov10", "Despite Denial, Trump Was Told on Trip to China About Spying on Nvidia's Jensen Huang", "The New York Times", "news", "primary_evidence",
      check("nyt_nov10", "It marked at least the second time in seven months that the president had been told of intelligence about Mr. Huang")),
 node("nymag-nov10", "nymag", "Trump Was Twice Warned About Jensen Huang's Spy Lover", "New York Magazine (Intelligencer)", "news", "repeats",
      check("nymag", "And it was the second time Trump had been informed that Huang may be compromised, having been previously briefed on the matter.")),
 node("narativ-nov13", "narativ", "Trump Urged Huang to Stay, Then Doubted Spy Finding", "Narativ", "news", "repeats",
      check("narativ", "Trump had been warned at least twice, late last year and again this spring, that Alice Huang, the woman Jensen Huang was seeing, was a suspected Chinese agent. He took no action either time, the Times reported.")),
 node("abc-nov16", "abc", "Trump says he 'would not mind' if Jensen Huang is reinstated as Nvidia CEO", "ABC News (Good Morning America)", "news", "reports",
      check("abc", "Trump had been briefed twice over the past year on Jensen Huang's relationship with Alice Huang by intelligence officials and Secretary of State Marco Rubio, a U.S. official and sources briefed on the matter told ABC News. The president did not take any action at the time, the sources said.")),
 node("nyt-nov22", "nyt_nov22", cache["nyt_source"]["headline"], "The New York Times", "news", "primary_evidence",
      "Text as republished verbatim by The Nightly (nytimes.com text is cut off by the paywall in Exa): " + NYT_CLAIM[0] + " " + NYT_CLAIM[1]),
 node("vinnews-nov22", "vinnews", "NYT: U.S. Tracked Alice Huang's Contacts With Chinese Spy Agency During Nvidia Scandal", "VINnews", "news", "repeats",
      check("vinnews", "President Donald Trump was briefed at least twice about Alice Huang's alleged intelligence connections and her relationship with Jensen Huang, according to U.S. officials cited by The Times.") + " " +
      check("vinnews", "Trump reportedly downplayed the concerns, citing Jensen Huang's importance to Nvidia and the American economy.")),
 node("mlq-nov23", "mlq", "Alice Huang was in touch with a Chinese intelligence officer from spring 2025 until this fall, NYT reports", "MLQ.ai", "news", "repeats",
      check("mlq", "President Trump was briefed at least twice on Huang's alleged intelligence connections and her relationship with Jensen Huang, according to US officials cited by the Times"), suspect_null=True),
 node("nightly-nov23", "nightly", "NEW YORK TIMES: US intelligence tracked Alice Huang's contacts during her affair with Nvidia boss", "The Nightly", "news", "repeats",
      check("nightly", NYT_CLAIM[0])),
 node("mario-post", "mario", "Mario Nawfal on X (post citing NYT)", "Mario Nawfal (X)", "social", "repeats", MARIO_SENTENCE, at_iso=MARIO_AT),
 node("archynewsy-nov23", "archynewsy", "Alice Huang Contacted Chinese Intelligence Officer for Over a Year, NYT Reports", "Archynewsy", "news", "repeats",
      check("archynewsy", "President Donald Trump was briefed twice by advisers before the scandal broke that Alice Huang was a Chinese operative involved with the Nvidia CEO, the Times reported.") + " " +
      check("archynewsy", "Both times Trump dismissed the risks and made clear he would not intervene, according to the same sources.")),
 node("tv10-nov23", "tv10", "Alice Huang Was in Contact With Chinese Intelligence", "TV10 Global", "news", "repeats",
      check("tv10", "Administration officials say Trump was briefed at least twice on Huang's ties to Chinese intelligence while she was involved with Nvidia's CEO, but chose not to intervene")),
 node("gomcgill-nov23", "gomcgill", "Trump declines to address report about briefings on alleged China spy links", "McGill Media", "news", "clarifies",
      check("gomcgill", "The report also said Trump had been briefed twice about the matter. But when PBS News' Liz Landers asked about the report, Trump declined to comment on the briefings.")),
 node("yahoo-nov24", "yahoo", "Trump says Jensen Huang's Nvidia return is not a national security risk. Why are others concerned?", "Yahoo News", "news", "repeats",
      check("yahoo", 'But Trump "downplayed the concerns" and refused to intervene')),
]
nodes.sort(key=lambda n: (n["at"] is None, n["at"] or 0))
next(n for n in nodes if n["id"] == "nyt-nov22")["snapshotUrl"] = U["nightly"]

def edge(id, frm, to, kind, key, quote, reason):
    return {"id": id, "fromId": frm, "toId": to, "kind": kind,
            "evidence": {"url": U[key], "quote": quote, "reason": reason}}

edges = [
 edge("e-qz-oct29", "qz-oct29", "nyt-oct29", "cites", "qz", check("qz", "according to The Times"),
      "Quartz attributes the single-briefing account to The Times, the same day as the NYT report."),
 edge("e-nov10-oct29", "nyt-nov10", "nyt-oct29", "cites", "inquirer",
      check("inquirer", "When first briefed on the issue late last fall, Trump chose to take no action, the New York Times reported last month."),
      "The Nov 10 NYT article (read through the Inquirer's syndicated copy) points back to NYT's earlier report. Matching it to the Oct 29 article is an inference from 'last month'."),
 edge("e-nymag-nov10", "nymag-nov10", "nyt-nov10", "cites", "nymag",
      check("nymag", "The New York Times reports that Secretary of State Marco Rubio briefed (or actually reminded) Trump aboard Air Force One"),
      "New York Magazine names the NYT and describes the Air Force One briefing from the Nov 10 article. Its headline already says 'Twice Warned'."),
 edge("e-narativ-nov10", "narativ-nov13", "nyt-nov10", "possible_derivation", "narativ",
      check("narativ", "He took no action either time, the Times reported."),
      "Says 'the Times reported' without naming the article. 'Late last year and again this spring' matches the Nov 10 'second time in seven months' framing. Inferred, not stated."),
 edge("e-nightly-nov22", "nightly-nov23", "nyt-nov22", "quotes", "nightly", check("nightly", NYT_CLAIM[0]),
      "Full republication of the NYT text under the NYT bylines. Used here as the source for the NYT wording."),
 edge("e-vinnews-nov22", "vinnews-nov22", "nyt-nov22", "cites", "vinnews",
      check("vinnews", "according to U.S. officials cited by The Times"),
      "Headline starts 'NYT:' and the lede attributes to The Times. Adds 'alleged' and 'reportedly'. Leaves out 'did not want to intervene'."),
 edge("e-mlq-vinnews", "mlq-nov23", "vinnews-nov22", "cites", "mlq",
      check("mlq", "The Times report, as relayed by VINnews"),
      "MLQ says it relayed the Times report through VINnews and repeats VINnews's wording."),
 edge("e-mario-nov22", "mario-post", "nyt-nov22", "possible_derivation", "mario",
      "According to the NYT, Trump was warned about Alice's intelligence ties at least TWICE while Jensen was still running Nvidia.",
      "The post says 'Source: NYT' but does not link an article, and Exa cannot read x.com. The Nov 22 article is inferred from timing (87 minutes earlier) and wording."),
 edge("e-archynewsy-nov22", "archynewsy-nov23", "nyt-nov22", "cites", "archynewsy",
      check("archynewsy", "the Times reported"),
      "Attributes to the Times. Drops 'at least', states 'a Chinese operative' without 'alleged', and says 'would not intervene'."),
 edge("e-tv10-nov22", "tv10-nov23", "nyt-nov22", "possible_derivation", "tv10",
      check("tv10", "Administration officials say Trump was briefed at least twice"),
      "Same two-briefing structure and the same reasoning as the NYT piece. The cached excerpt does not name the NYT. Inferred."),
 edge("e-yahoo-nov22", "yahoo-nov24", "nyt-nov22", "quotes", "yahoo",
      check("yahoo", 'But Trump "downplayed the concerns" and refused to intervene'),
      "Quotes the NYT phrase 'downplayed the concerns' and then restates the next NYT clause as 'refused to intervene', which is stronger than the NYT wording."),
 edge("e-gomcgill-nov22", "gomcgill-nov23", "nyt-nov22", "cites", "gomcgill",
      check("gomcgill", "The report also said Trump had been briefed twice about the matter."),
      "Reports the NYT story, then records that Trump declined to comment on the briefings when asked."),
]

# Wave counts straight from the cache rows.
wave = [r for r in cache["rows"] if r["wave"] in ("nov22_23_wave", "nyt_nov22_cited_by_seed") and "nytimes.com" not in r["publisher"] and r["date_quality"] == "exa_reported"]
wave.sort(key=lambda r: r["publishedDate"])
pubs = []
for r in wave:
    if r["publisher"] not in pubs: pubs.append(r["publisher"])
tenth = next(r for r in wave if r["publisher"] == pubs[9])
n_wave = len(wave)
n_pub = len(pubs)
print("wave pages", n_wave, "distinct publishers", n_pub, "10th relay", tenth["publisher"], tenth["publishedDate"], file=sys.stderr)

def ids(*xs): return list(xs)
milestones = [
 {"id": "m-earliest", "at": ms("2026-10-29T09:01:52Z"), "kind": "earliest_observed",
  "title": "First NYT report: one briefing, no action",
  "detail": "The earliest page in our results. NYT says Trump 'was briefed and took no action.' It describes one briefing, not two. Quartz repeats it 12 minutes later.",
  "nodeIds": ids("nyt-oct29", "qz-oct29"), "edgeIds": ids("e-qz-oct29")},
 {"id": "m-nov10", "at": ms("2026-11-10T19:27:59Z"), "kind": "wording_changed",
  "title": "One briefing becomes 'at least the second time'",
  "detail": "NYT's Nov 10 article says it 'marked at least the second time in seven months' that Trump was told. This is the first 'twice' framing in our results. New York Magazine headlines it 'Twice Warned' the same day.",
  "nodeIds": ids("nyt-nov10", "nymag-nov10", "narativ-nov13"), "edgeIds": ids("e-nov10-oct29", "e-nymag-nov10", "e-narativ-nov10")},
 {"id": "m-abc", "at": ms("2026-11-16T20:18:16Z"), "kind": "spread",
  "title": "ABC reports the same count from its own sources",
  "detail": "ABC News says a U.S. official and sources briefed on the matter told it Trump was briefed twice and took no action. It does not credit the NYT in the cached text, so we treat it as separate briefing sourcing—not two independent confirmations of the underlying allegation. Both outlets rely on unnamed officials.",
  "nodeIds": ids("abc-nov16"), "edgeIds": []},
 {"id": "m-nov22", "at": ms("2026-11-23T00:05:50Z"), "kind": "wording_changed",
  "title": "'Took no action' becomes 'did not want to intervene'",
  "detail": "NYT's Nov 22 article, read through verbatim republications, says advisers told Trump 'on at least two occasions' and that he 'made clear he did not want to intervene.' The source is 'U.S. officials with direct knowledge of the briefings.' It does not use 'reportedly' or 'alleged' in those sentences.",
  "nodeIds": ids("nyt-nov22", "nightly-nov23"), "edgeIds": ids("e-nightly-nov22")},
 {"id": "m-hedges", "at": ms("2026-11-23T00:54:14Z"), "kind": "wording_changed",
  "title": "First relay adds hedges and drops 'intervene'",
  "detail": "VINnews posts 48 minutes after the NYT. It adds 'alleged' and 'reportedly' and says only that Trump 'downplayed the concerns.' MLQ then copies the VINnews wording and says so.",
  "nodeIds": ids("vinnews-nov22", "mlq-nov23"), "edgeIds": ids("e-vinnews-nov22", "e-mlq-vinnews")},
 {"id": "m-post", "at": ms(MARIO_AT), "kind": "spread",
  "title": "The X post, 87 minutes after the NYT article",
  "detail": "Mario Nawfal posts 'According to the NYT... at least TWICE' and 'He reportedly chose not to intervene.' Exa cannot read x.com, so the link to the Nov 22 article is inferred from timing and wording.",
  "nodeIds": ids("mario-post"), "edgeIds": ids("e-mario-nov22")},
 {"id": "m-stronger", "at": ms("2026-11-23T03:07:56Z"), "kind": "wording_changed",
  "title": "Some relays drop 'at least' and harden the verb",
  "detail": "Archynewsy writes 'twice' and calls Alice Huang 'a Chinese operative' without 'alleged.' TV10 writes 'chose not to intervene.' Yahoo later writes 'refused to intervene.' The NYT wording is 'did not want to intervene.'",
  "nodeIds": ids("archynewsy-nov23", "tv10-nov23", "yahoo-nov24"), "edgeIds": ids("e-archynewsy-nov22", "e-tv10-nov22", "e-yahoo-nov22")},
 {"id": "m-spread", "at": ms(tenth["publishedDate"]), "kind": "spread",
  "title": f"Tenth publisher carries the Nov 22 report ({tenth['publisher']})",
  "detail": f"Our Exa results hold {n_wave} pages from {n_pub} publishers that carry the Nov 22 report between 00:54 UTC on Nov 23 and Nov 24. NYT's own Chinese edition and pages with suspect dates are not counted. This is the count we retrieved, not a full census.",
  "nodeIds": ids("vinnews-nov22", "archynewsy-nov23"), "edgeIds": ids("e-vinnews-nov22", "e-archynewsy-nov22")},
 {"id": "m-response", "at": ms("2026-11-23T18:01:48Z"), "kind": "official_response",
  "title": "Trump declines to comment on the briefings",
  "detail": "Asked by PBS News about the report, Trump 'declined to comment on the briefings.' We found no on-record confirmation or denial of the two briefings in our results.",
  "nodeIds": ids("gomcgill-nov23"), "edgeIds": ids("e-gomcgill-nov22")},
]
_nodes_by_id = {n["id"]: n for n in nodes}

def _milestone_at(m):
    dates = [
        _nodes_by_id[nid]["at"]
        for nid in m["nodeIds"]
        if nid in _nodes_by_id and _nodes_by_id[nid]["at"] is not None
    ]
    if not dates:
        return m["at"]
    if m["kind"] == "earliest_observed":
        return min(dates)
    return max(dates)

for _m in milestones:
    _m["at"] = _milestone_at(_m)
milestones.sort(key=lambda m: m["at"])

playback = {
 "investigation": {"id": "real-alice-huang-warnings", "question": U["mario"], "claim": cache["claim"], "status": "ready"},
 "nodes": nodes, "edges": edges, "milestones": milestones,
 "reaction": {"status": "unavailable", "buckets": []},
 "conclusion": {
  "asOf": ms("2026-12-12T06:13:00Z"),
  "assessment": "supported",
  "summary": "Two outlets with their own unnamed sources report that Trump was told about Alice Huang twice and took no action: The New York Times and ABC News. No one has confirmed it on the record, and Trump declined to comment on the briefings. NYT wording is 'did not want to intervene.' Later relays vary it from 'reluctant' to 'refused'. The X post repeats the NYT account and adds 'reportedly'. This reflects the sources we retrieved. It is not a ruling on any allegation about the people named.",
  "evidenceNodeIds": ["nyt-nov22", "nyt-nov10", "nyt-oct29", "abc-nov16", "gomcgill-nov23"],
  "unresolved": [
   "Which NYT article the X post cites. Exa cannot read x.com, so the Nov 22 article is inferred from timing and wording.",
   "nytimes.com text is cut off by the paywall. The Nov 22 wording comes from verbatim republications (The Nightly, Khaleej Times).",
   "Every account rests on unnamed U.S. officials. We found no on-record confirmation of the briefings.",
   "Whether Trump 'chose' not to intervene is the outlets' characterization. NYT says he 'made clear he did not want to intervene.'",
   "Whether ABC's reporting is fully separate from the NYT's. The cached ABC text does not credit the NYT.",
   "Exa dates are estimates. MLQ's date conflicts between search (01:29 UTC) and contents (06:12 UTC), so MLQ sits in the undated list."
  ]},
}

supplement_path = _REPO_ROOT / "data/cache/demo-claim-web-supplement.json"
supplement = json.loads(supplement_path.read_text(encoding="utf-8"))
nodes.extend(supplement["nodes"])
edges.extend(supplement["edges"])
milestones.extend(supplement["milestones"])
nodes.sort(key=lambda n: (n["at"] is None, n["at"] or 0))
milestones.sort(key=lambda m: m["at"])
_nodes_by_id.update({n["id"]: n for n in supplement["nodes"]})
playback["conclusion"]["evidenceNodeIds"].extend(supplement["evidenceNodeIds"])
playback["conclusion"]["unresolved"].append(
    "Publisher notices correct related coverage. No retraction of the two-briefing claim was located."
)

# Contract checks (same rules as playback-contract.ts)
ROLES = {"primary_evidence","reports","repeats","clarifies","corrects","retracts"}
KINDS = {"cites","quotes","possible_derivation","corrects","retracts"}
MK = {"earliest_observed","wording_changed","spread","official_response","correction","retraction"}
nid = {n["id"] for n in nodes}; eid = {e["id"] for e in edges}
assert len(nid) == len(nodes) and len(eid) == len(edges)
for n in nodes: assert n["role"] in ROLES and n["dateBasis"] in {"published","updated","archived","unknown"} and n["sourceType"] in {"government","research","news","social","other"}
for e in edges:
    assert e["kind"] in KINDS and e["fromId"] in nid and e["toId"] in nid, e["id"]
    if e["kind"] != "possible_derivation" or True:
        a = next(n for n in nodes if n["id"] == e["fromId"]); b = next(n for n in nodes if n["id"] == e["toId"])
        if a["at"] and b["at"]: assert b["at"] <= a["at"], ("target later than source", e["id"])
for m in milestones:
    assert m["kind"] in MK and all(i in nid for i in m["nodeIds"]) and all(i in eid for i in m["edgeIds"]), m["id"]
    _dates = [_nodes_by_id[i]["at"] for i in m["nodeIds"] if _nodes_by_id[i]["at"]]
    if _dates:
        if m["kind"] == "earliest_observed":
            assert m["at"] == min(_dates), m["id"]
        else:
            assert m["at"] == max(_dates), m["id"]
for i in playback["conclusion"]["evidenceNodeIds"]: assert i in nid
if problems:
    print("PROBLEMS:"); [print(" ", p) for p in problems]; sys.exit(1)
out = _REPO_ROOT / "data/cache/demo-claim-playback.real.json"
json.dump(playback, open(out, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
print("wrote", out, len(nodes), "nodes", len(edges), "edges", len(milestones), "milestones")
