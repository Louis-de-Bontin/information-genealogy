# Review brief for Information Genealogy

Review the early frontend on `fe/threejs-playback` in `Louis-de-Bontin/information-genealogy`. Compare it with `origin/master` and use the branch's description of offline replay in [the frontend README](README.md). Review the fullscreen design and tasks 01–04. Report findings with file and line references. Leave implementation to the frontend owner.

## What the demo should do

A viewer opens a cached investigation and follows how a claim appeared and changed over time. The left column holds the query, current dated answer, and answer history. The middle holds the current event, claim wording comparisons, source evidence, and any eligible charts. The rightmost 43% is approximately 40% constellation and 3% date rail. Historical time moves from bottom to top. Stars rise and fade in, curved paths trace into view, and modest depth makes the graph worth rotating. The front-on view should make the dated sources easy to see and pick without rotation. Hovering on a star previews its publisher and excerpt in the middle. Selecting a star pauses playback and keeps the source available to read. The date rail shows the current date and supports direct scrubbing and chapter jumps.

## Setup and walkthrough

```bash
git fetch origin
git switch --track origin/fe/threejs-playback
cd frontend
npm ci
npm run dev
```

Use the URL Vite prints. Test a desktop viewport such as 1440 × 900 and a narrow viewport such as 390 × 844.

1. Use **Mario Nawfal post**, or paste `https://x.com/MarioNawfal/status/2124677596520518112` into the query field and submit. The route should load the research-backed replay from the repository cache. The findings concern what the retrieved reporting says. The specific article behind the post is inferred, and this case has no reaction sample or retraction in the retrieved data.
2. Select **Replay story**. Watch from the earliest report to the final finding. Hover, click, orbit, scrub both directions, jump to a chapter, and resume. Confirm that sources, links, quotes, findings, and bars agree with the visible date.
3. Choose **Riverton transit** and replay. This case is fictional. Check the two wordings and the retraction at the event date, then compare the reaction sample before and after that date.
4. Repeat the key controls with the keyboard, with reduced motion enabled, and with WebGL disabled if your environment supports both settings. Check whether the source list and controls remain usable.

```bash
npm run build
(cd ../contracts && npm ci && npm run validate)
```

## Task scope and acceptance checks

| Task | What to review | Where to start |
| --- | --- | --- |
| 01 · Fixture-driven route | The app boots without service credentials. The post URL resolves to the cached research case and the fictional case is labeled. Unsupported input gives a clear response. Switching cases resets playback and selection. | `src/App.tsx`, `src/cases.ts`, `../contracts/fixtures/demo-claim-real.ts` |
| 02 · Three.js source graph | Time is legible from bottom to top at the default angle. Source colors and documented, inferred, and revision paths match the legend. New stars can arrive without shifting existing anchors. Check hover, picking, the overlap picker, orbit, reset, WebGL fallback, and the feel of the reveal. Flag any performance issue you can reproduce during a dense beat. | `src/GraphCanvas.tsx`, `src/graphScene.ts`, `src/graphLayout.ts`, `src/starMaterial.ts`, `src/sourceStyle.ts` |
| 03 · Historical playback | One playhead drives all panels. Backward seeking hides future evidence. Each answer stays up for at least three seconds of active autoplay. Orbit and source selection pause. Resume returns the camera to the story view without jumping the date. The clock stops advancing in a hidden tab. Check the local revision handoff in the controller if you can supply a newer payload. | `src/story.ts`, `src/useStoryController.ts`, `src/TimelineControls.tsx` |
| 04 · Evidence and reaction | The middle panel identifies the active event, shows a meaningful comparison when wording changes, and links to the page containing each excerpt or relationship quote. Check citation direction and the unresolved items at the end. Published polls and observed X samples should be labeled and dated. The Mario case uses **Retrieved coverage**. Riverton shows fictional reaction counts and sample size. | `src/EvidencePanel.tsx`, `src/cases.ts`, `src/styles.css` |

Pay particular attention to timeline and graph alignment, cramped rail markers, readability at the default camera angle, whether hover shifts the middle panel, keyboard focus, and whether animation helps viewers follow the story at normal presentation speed.

## Offline integration boundary

The current frontend reads the completed cache and runs historical playback. The repo also has materialized replay frames that simulate discovery and an offline Exa mock that can produce an `InvestigationPlayback` payload. The team still needs to connect its pieces for one initial mock test. Call out adapter and handoff gaps that would block that rehearsal. Live Convex, real-time Exa and Grok requests, and the three-hour verification cache are outside this review.

## Review output

- Give a verdict for the offline rehearsal. Use **ready**, **ready with fixes**, or **blocked**.
- List actionable findings in severity order. Include the affected task, file and line, steps to reproduce, expected behavior, and a proposed fix.
- Give a short pass or gap summary for each of tasks 01–04 and for the fullscreen design.
- List the commands and browser scenarios you ran. Mark any checks you could not complete so the team knows what to verify on the demo device.
