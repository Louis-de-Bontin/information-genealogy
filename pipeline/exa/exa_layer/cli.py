"""CLI: python -m exa_layer.cli "<claim>" --mode offline --out out.json"""
from __future__ import annotations

import argparse
import json
import sys

from exa_layer.adapter import build_output, to_contract_dict


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Exa layer: claim -> exa_layer_contract.json output")
    ap.add_argument("claim")
    ap.add_argument("--mode", default="offline", choices=["offline", "normal", "cache_first", "live"],
                    help="default offline (cache only, never touches the network)")
    ap.add_argument("--out", help="write JSON here (default stdout)")
    a = ap.parse_args(argv)
    data = to_contract_dict(build_output(a.claim, cache_mode=a.mode))
    text = json.dumps(data, indent=2, ensure_ascii=False)
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            f.write(text + "\n")
        print("wrote %s: %d searches, %d mentions, %d warnings" % (a.out, len(data["searches"]), len(data["mentions"]), len(data["warnings"])), file=sys.stderr)
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
