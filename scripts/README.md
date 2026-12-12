# scripts

Local smoke (contracts + real playback rebuild):

```bash
./scripts/smoke-local.sh
```

Contract validation only:

```bash
cd contracts && npm ci && npm run validate
```

Demo playback rebuild (quote-checked against Exa cache):

```bash
python scripts/research/build_playback.py
```

Writes `data/cache/demo-claim-playback.real.json`. See `docs/research/demo-claim-findings.md`.

Retired: `validate_graph.py` (graph-contract v0.1). See `docs/archive/`.