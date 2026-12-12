"""D1 Exa payload for the offline demo.

The contract file ships a trimmed example (9 of 125 mentions) that omits
TechCrunch. The pitch mutation is that page, and its quote is the sentence
recorded in docs/archive/graph-contract.md from Ezra's cache. `load_demo_exa` inserts
that one mention when the export does not already contain it.
"""

from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

from ai_layer.paths import EXA_SCHEMA_PATH

_FIXTURE = Path(__file__).resolve().parent / "fixtures" / "techcrunch_mention.json"
_TECHCRUNCH_ID = "m_1491b774fb"


def load_trimmed_example() -> dict[str, Any]:
    schema = json.loads(EXA_SCHEMA_PATH.read_text(encoding="utf-8"))
    example = schema["examples"][0]
    return copy.deepcopy(example)


def load_techcrunch_mention() -> dict[str, Any]:
    return json.loads(_FIXTURE.read_text(encoding="utf-8"))


def load_demo_exa() -> dict[str, Any]:
    exa = load_trimmed_example()
    mentions = list(exa.get("mentions") or [])
    if not any(mention.get("id") == _TECHCRUNCH_ID for mention in mentions):
        mentions.append(load_techcrunch_mention())
        warnings = list(exa.get("warnings") or [])
        warnings.append(
            "AI demo input inserted TechCrunch mention m_1491b774fb from the "
            "documented D1 quote. Drop this once the full Exa export includes it."
        )
        exa["warnings"] = warnings
    exa["mentions"] = mentions
    return exa
