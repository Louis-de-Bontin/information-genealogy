"""Shared fixtures: no live xAI/Grok calls during tests."""
from __future__ import annotations

import socket
import sys
from pathlib import Path

import pytest

AI_DIR = Path(__file__).resolve().parents[1]
if str(AI_DIR) not in sys.path:
    sys.path.insert(0, str(AI_DIR))

_LOCAL_HOSTS = frozenset({"127.0.0.1", "localhost", "::1"})


class NetworkTripwire(AssertionError):
    pass


def _is_local_address(address: object) -> bool:
    if not isinstance(address, tuple) or not address:
        return False
    host = address[0]
    if isinstance(host, str):
        return host in _LOCAL_HOSTS
    return False


@pytest.fixture(autouse=True)
def no_live_grok_or_outbound_network(monkeypatch):
    hits: list[tuple] = []
    real_connect = socket.socket.connect
    real_connect_ex = socket.socket.connect_ex
    real_create_connection = socket.create_connection

    def guarded_connect(self, address, *args, **kwargs):
        if _is_local_address(address):
            return real_connect(self, address, *args, **kwargs)
        hits.append(address)
        raise NetworkTripwire("network access attempted during an offline test")

    def guarded_connect_ex(self, address):
        if _is_local_address(address):
            return real_connect_ex(self, address)
        hits.append(address)
        return 111

    def guarded_create_connection(address, *args, **kwargs):
        if _is_local_address(address):
            return real_create_connection(address, *args, **kwargs)
        hits.append(address)
        raise NetworkTripwire("network access attempted during an offline test")

    monkeypatch.delenv("XAI_API_KEY", raising=False)
    monkeypatch.delenv("GROK_API_KEY", raising=False)
    monkeypatch.setattr(socket.socket, "connect", guarded_connect)
    monkeypatch.setattr(socket.socket, "connect_ex", guarded_connect_ex)
    monkeypatch.setattr(socket, "create_connection", guarded_create_connection)
    yield hits
    assert not hits, "network tripwire fired: %r" % hits