#!/usr/bin/env python3
"""CI and repo entry point: graph validation with schema + semantic checks."""

from __future__ import annotations

import runpy
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
_SKILL_VALIDATOR = REPO_ROOT / ".agents" / "skills" / "graph-contract" / "validate_graph.py"


if __name__ == "__main__":
    if len(sys.argv) == 1:
        paths = sorted((REPO_ROOT / "data" / "cache").glob("*.json"))
        if not paths:
            print("No graph JSON files to validate", file=sys.stderr)
            sys.exit(1)
        sys.argv = [sys.argv[0], *[str(p) for p in paths]]
    runpy.run_path(str(_SKILL_VALIDATOR), run_name="__main__")