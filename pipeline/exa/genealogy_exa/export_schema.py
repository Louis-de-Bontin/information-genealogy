"""Write the JSON Schema for the Claim Engine contract: python -m genealogy_exa.export_schema"""
import json
from pathlib import Path

from .models import ProvenanceRecord

SCHEMA_PATH = Path(__file__).resolve().parent.parent / "schema" / "provenance_record.schema.json"


def build_schema() -> dict:
    s = ProvenanceRecord.model_json_schema()
    s["$schema"] = "https://json-schema.org/draft/2020-12/schema"
    s["title"] = "ProvenanceRecord"
    return s


if __name__ == "__main__":
    SCHEMA_PATH.parent.mkdir(parents=True, exist_ok=True)
    SCHEMA_PATH.write_text(json.dumps(build_schema(), indent=2) + "\n", encoding="utf-8")
    print("wrote", SCHEMA_PATH)
