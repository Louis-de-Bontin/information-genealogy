---
name: reactflow-provenance-graph
description: Build the provenance graph UI with React Flow (@xyflow/react) and dagre. Use when writing or changing graph layout, custom source nodes, relationship edges, milestones, or the node detail panel. Consumes InvestigationPlayback from getPlayback.
---

# React Flow provenance graph (Frontend role)

Decision D2: `@xyflow/react` with `@dagrejs/dagre`, `rankdir: 'LR'`. Facts: `docs/stack/graph-frontend.md`, https://reactflow.dev/learn .

## Setup

```bash
npm install @xyflow/react @dagrejs/dagre
```

Import `@xyflow/react/style.css`. Parent needs width and height. Register custom `nodeTypes` outside the component.

## Mapping from InvestigationPlayback

| Playback | UI |
|---|---|
| `SourceNode` | custom node: publisher, `sourceType`, `at`, excerpt, role badge |
| `role: primary_evidence` | origin styling; pair with `earliest_observed` milestone |
| `at: null` | side list, not on timeline |
| `edge kind: cites` | solid documented link |
| `edge kind: quotes` | solid with quote preview |
| `edge kind: possible_derivation` | dashed inferred link |
| `edge kind: corrects` / `retracts` | accent styling |
| `wording_changed` milestone | diff / highlight panel |
| `reports` vs `repeats` | independent vs repetition badges (roles) |
| Placeholder publishers in demo fixture | EXAMPLE label |

## Layout

- Dagre `LR` by lineage; show `at` on nodes for timeline reading.
- Re-run layout when batches arrive from `getPlayback` or `replayFrames`.

## Detail panel

- Click node: full `excerpt`, `url`, `snapshotAt` badge when set.
- Click edge: `evidence.reason` and optional `evidence.quote`.

Contract types: `contracts/playback-contract.ts` (`playback-contract` skill).