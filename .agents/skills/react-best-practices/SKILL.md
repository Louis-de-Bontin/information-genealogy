---
name: react-best-practices
description: React review checklist for the `frontend/` app (Vite SPA, React Flow graph, Convex hooks). Use after editing several TSX components, before opening a PR, and when the graph feels slow or janky.
---

# React best practices (frontend role)

Condensed from Vercel's react-best-practices skill (70 rules, 8 categories). This repo is a Vite single-page app on Vercel, so the Next.js and server-component rules are dropped. Keep the ones below.

## Priority order

1. **No waterfalls.** Start independent fetches together with `Promise.all`. Do not await inside a branch that does not need the value.
2. **Small bundle.** Import from the file, not from a barrel. Load heavy parts (diff viewer, narration player) with `React.lazy` when they are not on first paint. Do not add a UI kit for one component.
3. **Few re-renders.**
   - Define `nodeTypes` and `edgeTypes` for React Flow outside the component, or memoize them. A new object each render remounts every node.
   - Wrap custom node components in `memo`. Hoist default non-primitive props to constants.
   - Derive values during render. Do not copy props into state with an effect.
   - Use primitives in effect dependency arrays. Use functional `setState` for stable callbacks.
   - Put interaction logic in event handlers, not effects.
4. **Rendering.** Hoist static JSX. Use a ternary, not `&&`, when the left side can be `0`. Use `startTransition` for non-urgent updates such as filtering a large list.
5. **JavaScript.** Build a `Map` for repeated lookups (node by id). Use `Set` for membership. Combine chained `filter`/`map` on big arrays. Return early.

## Graph-specific rules

- Run dagre once per graph change, not per render. Memoize the layout on the node and edge ids.
- When Convex streams nodes in, append to state and re-layout in a batch (animate the position change). Do not re-layout per node.
- Keep node data small: id, kind, title, source, date, short excerpt. Fetch full text on click.
- Animate with CSS or React Flow `animated` edges. Do not animate SVG elements directly. Animate a wrapper div.
- Null-dated nodes stay off the timeline axis. Show them in a side list.
- Show the EXAMPLE label whenever `is_example` is true.

## Accessibility and quality

- Buttons are `button`. Icon buttons have an `aria-label`. Visible focus rings.
- Color is never the only signal. Edge types also differ by dash pattern or label.
- Loading, empty and error states exist for the graph and the detail panel.
- No secrets in client code. Only `VITE_*` variables reach the browser, and they are public.

## Before a PR

```bash
cd frontend && npm run lint && npm run typecheck && npm run build
```

Source: https://github.com/vercel-labs/agent-skills (react-best-practices, packaged in the Vercel plugin). Rule names are Vercel's. Full rule texts are not copied here to keep the pack small.
