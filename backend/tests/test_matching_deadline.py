import socket
import time

from app import matching


def _closed_local_url() -> str:
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    return f"http://127.0.0.1:{port}"


def test_run_match_closed_port(monkeypatch):
    monkeypatch.setenv("MATCH_TIMEOUT_S", "3")
    monkeypatch.delenv("XAI_API_KEY", raising=False)
    monkeypatch.delenv("GROK_API_KEY", raising=False)
    started = time.monotonic()
    out = matching.run_match_endpoint("10% brain", _closed_local_url())
    assert time.monotonic() - started < matching.match_ceiling_s() + 0.5
    assert out["kind"] in {"fresh", "unrelated", "skipped"}