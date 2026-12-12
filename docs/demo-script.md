# Demo script (3 minutes, playback-first)

**Entry (D12/D13):** [Mario Nawfal X post](https://x.com/MarioNawfal/status/2124677596520518112). **Stage:** local replay of `demoClaimRealMaterializedFrames` or `data/cache/demo-claim-playback.real.json`. No live Exa or Grok during the pitch (see `CONTRIBUTING.md`). The 3D graph may lag behind playback; narrate from milestones and conclusion.

Full post text for the seed node: `data/cache/inputs/mario-nawfal-2124677596520518112.txt` (X oEmbed truncates).

## 0:00 to 0:40 — Hook

Trace how a high-reach post relates to earlier reporting: sources, wording changes, what is still unknown. This is sourcing discipline, not a verdict on real people.

## 0:40 to 1:10 — What we can say

- NYT and ABC both report Trump was briefed twice about Alice Huang and took no action—each cites **unnamed** officials. That is two briefing accounts, not two independent confirmations of the underlying allegation.
- The X post attributes the story to the NYT; link to the Nov 22 article is **inferred** (Exa cannot read x.com).
- Conclusion in playback is `supported` for what the **retrieved pages** report, with explicit limits in `unresolved`.

## 1:10 to 2:30 — Playback beats (real fixture)

1. Earliest NYT: one briefing, “took no action.”
2. Nov 10: “at least the second time” framing.
3. ABC (Nov 16): separate sourcing line; still unnamed.
4. Nov 22 NYT wording via republication (paywall); “did not want to intervene.”
5. Relays add hedges or harden verbs (`chose` → `refused`).
6. Mario post (full excerpt): cites NYT, adds “reportedly.”
7. Trump declined to comment on the briefings (McGill Media).
8. End on conclusion + `unresolved` list.

## 2:30 to 3:00 — Close

Exa cache + Grok worker built this offline. Locally: Convex optional; replay frames work without it. Integration (live `publishBatch`) is follow-on work.