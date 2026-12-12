#!/usr/bin/env python3
"""Validate graph JSON files against contracts/graph-contract.json."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

REPO_ROOT = Path(__file__).resolve().parents[1]
SCHEMA_PATH = REPO_ROOT / "contracts" / "graph-contract.json"


def load_schema() -> dict:
    return json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))


def validate_file(path: Path, validator: Draft202012Validator) -> list[str]:
    data = json.loads(path.read_text(encoding="utf-8"))
    errors = sorted(validator.iter_errors(data), key=lambda e: list(e.path))
    return [f"{path}: {'/'.join(map(str, e.path)) or '<root>'}: {e.message}" for e in errors]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "paths",
        nargs="*",
        type=Path,
        help="Graph JSON files (default: data/cache/*.json)",
    )
    args = parser.parse_args()

    paths = args.paths or sorted((REPO_ROOT / "data" / "cache").glob("*.json"))
    if not paths:
        print("No graph JSON files to validate", file=sys.stderr)
        return 1

    schema = load_schema()
    validator = Draft202012Validator(schema, format_checker=FormatChecker())

    all_errors: list[str] = []
    for p in paths:
        if not p.is_file():
            all_errors.append(f"{p}: not found")
            continue
        all_errors.extend(validate_file(p, validator))

    if all_errors:
        for line in all_errors:
            print(line, file=sys.stderr)
        print(f"{len(all_errors)} error(s)", file=sys.stderr)
        return 1

    print(f"OK: {len(paths)} file(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())