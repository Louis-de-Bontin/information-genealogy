#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT/contracts" && npm ci && npm run validate
cd "$ROOT" && python3 scripts/research/build_playback.py
echo "smoke-local: ok"