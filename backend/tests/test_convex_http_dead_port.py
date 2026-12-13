import socket
import threading
import time

from fastapi.testclient import TestClient

from app.convex_http import probe_convex_http
from app.main import app
from app.matching import match_ceiling_s, run_match_endpoint


def _closed_local_url() -> str:
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    return f"http://127.0.0.1:{port}"


def test_http_probe_rejects_closed_port_quickly():
    url = _closed_local_url()
    started = time.monotonic()
    assert probe_convex_http(url, timeout_s=1.0) is False
    assert time.monotonic() - started < 2.0


def test_match_endpoint_on_closed_port_within_ceiling_and_health_stays_up(monkeypatch):
    monkeypatch.setenv("MATCH_TIMEOUT_S", "3")
    monkeypatch.delenv("XAI_API_KEY", raising=False)
    monkeypatch.delenv("GROK_API_KEY", raising=False)
    dead = _closed_local_url()
    monkeypatch.setenv("CONVEX_URL", dead)

    client = TestClient(app)
    health_codes: list[int] = []
    stop = threading.Event()

    def poll_health() -> None:
        while not stop.is_set():
            health_codes.append(client.get("/health").status_code)
            time.sleep(0.05)

    poller = threading.Thread(target=poll_health, daemon=True)
    poller.start()
    started = time.monotonic()
    response = client.post("/investigations/match", json={"input": "humans use 10% brain"})
    elapsed = time.monotonic() - started
    stop.set()
    poller.join(timeout=2.0)

    assert response.status_code == 200
    assert elapsed < match_ceiling_s() + 0.5
    assert health_codes, "expected concurrent /health polls during match"
    assert all(code == 200 for code in health_codes)


def test_run_match_endpoint_closed_port_no_native_client(monkeypatch):
    monkeypatch.setenv("MATCH_TIMEOUT_S", "3")
    monkeypatch.delenv("XAI_API_KEY", raising=False)
    monkeypatch.delenv("GROK_API_KEY", raising=False)
    dead = _closed_local_url()
    started = time.monotonic()
    out = run_match_endpoint("humans use 10% brain", dead)
    elapsed = time.monotonic() - started
    assert elapsed < match_ceiling_s() + 0.5
    assert out["kind"] in {"fresh", "unrelated", "skipped"}