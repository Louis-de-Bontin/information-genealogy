# Graph frontend cheat sheet: React Flow vs Cytoscape.js

Verified 12 Dec 2026 against reactflow.dev and js.cytoscape.org (plus the official extension READMEs on GitHub).

## Recommendation
**React Flow (`@xyflow/react`) with dagre layout.** Why: nodes are normal React components, so a claim card with text, date, source and a mutation diff is plain JSX, and dagre gives a left-to-right or top-to-bottom lineage layout almost as a drop-in, which is the fastest route to a readable 3-minute demo.

## React Flow
- Install: `npm install @xyflow/react`. Vite template: `npx degit xyflow/vite-react-flow-template app-name`.
- Must import `@xyflow/react/style.css`, and the parent element needs a width and height. With Tailwind 4, import the React Flow CSS after `tailwindcss` in the global CSS file.
- Data model: `nodes = [{ id, position: {x, y}, data: { label, ...anything }, type? }]`, `edges = [{ id, source, target, type?, animated?, label?, markerEnd?, data? }]`.
- Built-in edge types: `default` (bezier), `smoothstep`, `step`, `straight`. Custom nodes are React components registered in `nodeTypes` (define it outside the component to avoid re-renders).
- Events: `onNodeClick` opens the node detail panel ("click any node to see the original text").
- Layout: React Flow has no built-in layout. Dagre: "a simple library for layouting directed graphs... If you need to organize your flows into a tree, we highly recommend dagre." Use `rankdir: 'LR'` for a timeline-like left-to-right lineage. Dagre positions are center-anchored; subtract half the node width/height for React Flow's top-left anchor (shown in the official example). Package in the example: `@dagrejs/dagre`.
- ELK (`elkjs`): more configurable (`elk.algorithm: 'layered'`), runs asynchronously, more complex; the docs say they don't often recommend it because of complexity.
- Note: the dagre example is static; if nodes change, re-run the layout.
- Animation: edges have a built-in `animated: true` (moving dashes) for the default edge type; custom edges can animate SVG along the path (e.g. `<animateMotion>`). Viewport pan/zoom animation exists via the viewport API (not re-checked in detail here).
- Sources: https://reactflow.dev/learn , https://reactflow.dev/learn/layouting/layouting , https://reactflow.dev/examples/layout/dagre , https://reactflow.dev/examples/layout/elkjs , https://reactflow.dev/examples/edges/animating-edges , https://reactflow.dev/learn/customization/custom-nodes , https://reactflow.dev/api-reference/types/edge , https://reactflow.dev/api-reference/react-flow

## Cytoscape.js
- Install: `npm install cytoscape` (latest line 3.35 per docs). React wrapper: `npm install react-cytoscapejs` plus `cytoscape`.
- Data model: elements as a flat array `[{ data: { id }, position? , classes? }]` for nodes and `[{ data: { id, source, target } }]` for edges, or `{ nodes: [...], edges: [...] }`. Compound nodes via `data.parent`.
- Rendering is canvas plus a stylesheet (selectors like `node`), not React components, so rich HTML node cards are harder (judgment).
- Layouts: built-in include `breadthfirst`, `preset`, grid, circle, concentric, cose and others. Hierarchical DAG layouts come from extensions: `cytoscape-dagre` (`npm install cytoscape-dagre`, `cytoscape.use(dagre)`, options `rankDir: 'TB' | 'LR'`, `animate`) and `cytoscape-elk` (`npm install cytoscape-elk`). The Cytoscape blog says dagre "should be one of the first layouts that you try if your graph is a DAG".
- Animation: `cy.animate({ fit | pan | zoom }, { duration })` for viewport moves; dagre/elk extensions support `animate: true` to transition node positions.
- Sources: https://js.cytoscape.org/ , https://blog.js.cytoscape.org/2020/05/11/layouts/ , https://github.com/cytoscape/cytoscape.js-dagre , https://github.com/cytoscape/cytoscape.js-elk , https://github.com/plotly/react-cytoscapejs

## Timeline-style provenance layout (either library)
Order nodes left to right by date (origin on the left), rank by lineage with dagre `LR`, color edges by type (`derived-from`, `similar-to`, `mutated-to`), and keep undated nodes out of the timeline or mark them (Ezra found 22 of 100 Exa results had no publishedDate).
