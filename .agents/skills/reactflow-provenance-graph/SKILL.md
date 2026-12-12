---
name: reactflow-provenance-graph
description: Build the provenance graph UI with React Flow (@xyflow/react) and dagre. Use when writing or changing graph layout, custom claim nodes, mutation diffs, edge styles, the timeline, or the node detail panel.
---

# React Flow provenance graph (Frontend role)

Decision D2: `@xyflow/react` with `@dagrejs/dagre`, `rankdir: 'LR'`. Facts are from `docs/stack/graph-frontend.md` and https://reactflow.dev/learn . For an LLM-readable index of the React Flow docs use https://reactflow.dev/llms.txt (also `/llms-medium.txt` and `/llms-full.txt`).

## Setup

```bash
npm install @xyflow/react @dagrejs/dagre
```

- Import `@xyflow/react/style.css`. The parent element needs a width and a height. With Tailwind 4, import the React Flow CSS after `tailwindcss`.
- Nodes: `{ id, position, data, type }`. Edges: `{ id, source, target, type?, animated?, label?, markerEnd?, data? }`.
- Register custom nodes in `nodeTypes` defined outside the component.
- React Flow has no layout engine. Run dagre, then subtract half the node width and height, because dagre positions are center-anchored and React Flow is top-left anchored. Re-run layout whenever nodes change.

## Mapping from the contract

| Contract | React Flow |
|---|---|
| node (`kind: doc`) | custom `claimNode`: title, source, date, short `text`, stance badge, origin highlight |
| node `published_at: null` | not on the timeline. Listed in a side panel |
| node `is_origin` | origin styling and a camera focus when it appears |
| node `independence` | border or badge: independent vs repetition |
| edge `derived-from` | solid line |
| edge `similar-to` | dashed line |
| edge `mutated-to` | accent color, label "mutated", click opens the diff |
| edge `confidence` | line opacity or width. Show the number in the hover |
| edge `evidence` | hover tooltip |
| `is_example` | EXAMPLE banner on the canvas |

Do not rely on color alone. Edge types also differ by dash pattern and label.

## Layout

- Left to right by lineage with dagre `LR`. Keep the date visible on each node so order reads as a timeline.
- Aim for 20 to 40 nodes. If the layout is unreadable with 20 or more nodes at hour 4, collapse clusters (`cluster_id`) into one node with a count. Reopen on click.
- Animate edges with `animated: true` on the default edge, and animate the position change when new nodes stream in. Use `fitView` with a duration after each batch.

## Detail panel

Click a node: original quote (`excerpt` or `text`), source link, date, stance, cluster. Click a `mutated-to` edge: side-by-side `diff.before` and `diff.after`, with the changed words highlighted. This is the demo's money moment (step 4). Make it big and readable on a projector.

## Check

```bash
cd frontend && npm run typecheck && npm run build
```

Also load the cached demo graph and confirm the origin, the mutation diff and the summary panel render with the network off (`offline-demo-mode`).
