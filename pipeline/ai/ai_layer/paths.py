"""Repo paths owned by the AI layer."""

from pathlib import Path

# pipeline/ai/ai_layer/paths.py -> information-genealogy/
REPO_ROOT = Path(__file__).resolve().parents[3]
GRAPH_SCHEMA_PATH = REPO_ROOT / "contracts" / "graph-contract.json"
EXA_SCHEMA_PATH = REPO_ROOT / "contracts" / "exa_layer_contract.json"
CACHE_DIR = REPO_ROOT / "data" / "cache"
D1_GRAPH_PATH = CACHE_DIR / "d1-graph.json"
