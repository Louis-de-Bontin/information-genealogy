"""Shared fixtures. Every test runs with no network: any Exa SDK request or socket connect raises."""
from __future__ import annotations

import json
import socket
import sys
from pathlib import Path

import pytest

EXA_DIR = Path(__file__).resolve().parents[1]          # pipeline/exa
REPO_ROOT = EXA_DIR.parents[1]
if str(EXA_DIR) not in sys.path:
    sys.path.insert(0, str(EXA_DIR))

CONTRACT_PATH = REPO_ROOT / "contracts" / "exa_layer_contract.json"
CACHE_DIR = REPO_ROOT / "data" / "cache" / "exa" / "genealogy_exa"
EXAMPLE_OUTPUT = REPO_ROOT / "data" / "cache" / "exa" / "_output_great_wall_offline.json"
GREAT_WALL_QUERY = "Great Wall of China visible from space claim origin"


class NetworkTripwire(AssertionError):
    pass


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    """Fail loudly if anything tries to reach Exa or open a socket."""
    hits = []

    def boom(*a, **k):
        hits.append(a[:2])
        raise NetworkTripwire("network access attempted during an offline test")

    monkeypatch.delenv("EXA_API_KEY", raising=False)
    monkeypatch.setenv("EXA_LAYER_CACHE_DIR", str(CACHE_DIR))
    import exa_py.api
    monkeypatch.setattr(exa_py.api.Exa, "request", boom)
    monkeypatch.setattr(socket.socket, "connect", boom)
    monkeypatch.setattr(socket.socket, "connect_ex", boom)
    monkeypatch.setattr(socket, "create_connection", boom)
    yield hits
    assert not hits, "network tripwire fired: %r" % hits


@pytest.fixture(scope="session")
def contract():
    return json.loads(CONTRACT_PATH.read_text(encoding="utf-8"))


@pytest.fixture(scope="session")
def raw_cache():
    """Real cached Exa search responses, read directly (independent of the adapter)."""
    out = {}
    for p in sorted(CACHE_DIR.glob("*.raw.json")):
        e = json.loads(p.read_text(encoding="utf-8"))
        if e["endpoint"] == "search":
            out[p.name[: -len(".raw.json")]] = e
    return out
