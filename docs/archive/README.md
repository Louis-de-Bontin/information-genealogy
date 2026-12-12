# Archived contracts

## graph-contract v0.1 (retired 2026-12-12, D11)

The provenance graph JSON handoff (`graph-contract.json`, `graph-contract.md`) is retired. The single frontend and Convex contract is now:

- `contracts/playback-contract.ts`
- `contracts/playback-validators.ts`
- Fixtures: `contracts/fixtures/riverton.ts`, `contracts/fixtures/demo-claim.ts`

Legacy mapping for readers of old skills or Exa pipeline docs:

| Old graph concept | Playback contract |
|-------------------|-------------------|
| Origin | `role: primary_evidence` + `earliest_observed` milestone |
| Mutation | `wording_changed` milestone |
| Independent evidence | `role: reports` + `cites` edges |
| Repetition | `role: repeats` + `quotes` / `possible_derivation` edges |