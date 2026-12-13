import time

from ai_layer import claim_match as cm
from ai_layer.grok_client import GrokUnavailable


def test_classify_respects_grok_timeout(monkeypatch):
    def slow_complete(**_kwargs):
        time.sleep(20)
        return {"relationship": "variant", "reason": "x", "aspect": "number", "matched_id": "a"}

    monkeypatch.setattr("ai_layer.claim_match.complete_json", slow_complete)
    candidates = [cm.ClaimCandidate("a", "ten percent brain", "10% brain", 0.9)]
    started = time.monotonic()
    out = cm.classify_claim_match("15% brain", candidates, grok_timeout_s=0.2)
    assert time.monotonic() - started < 5.0
    assert out.relationship == "unrelated"