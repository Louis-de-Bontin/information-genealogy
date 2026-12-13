from ai_layer import claim_match as cm
from ai_layer.grok_client import GrokUnavailable


def test_matching_disabled(monkeypatch):
    monkeypatch.setenv("MATCHING_ENABLED", "off")
    assert cm.matching_enabled() is False


def test_prefilter_orders_by_overlap():
    pool = [
        {"investigationId": "a", "canonicalClaim": "humans use ten percent brain", "displayClaim": "10% brain"},
        {"investigationId": "b", "canonicalClaim": "facebook video sound", "displayClaim": "85% sound off"},
    ]
    hits = cm.prefilter_candidates("humans only use 10 percent of their brains", pool, limit=5)
    assert hits[0].investigation_id == "a"


def test_classify_fallback_on_grok_error(monkeypatch):
    def boom(*_a, **_k):
        raise GrokUnavailable("no key")

    monkeypatch.setattr(cm, "complete_json", boom)
    candidates = [
        cm.ClaimCandidate("x", "humans ten percent brain", "10% brain myth", 0.9),
    ]
    out = cm.classify_claim_match("humans use 10% brain", candidates)
    assert out.relationship == "unrelated"
    assert "unavailable" in out.reason.lower()


def test_classify_same_with_stubbed_grok(monkeypatch):
    def fake(*_a, **_k):
        return {
            "relationship": "same",
            "reason": "Same stat, pluralized.",
            "aspect": "none",
            "matched_id": "inv-1",
        }

    monkeypatch.setattr(cm, "complete_json", fake)
    candidates = [
        cm.ClaimCandidate("inv-1", "humans ten percent brain", "10% of brain", 0.95),
    ]
    out = cm.classify_claim_match("humans only use 10% of their brains", candidates)
    assert out.relationship == "same"
    assert out.matched_investigation_id == "inv-1"


def test_classify_uses_match_classify_timeout_env(monkeypatch):
    seen: dict[str, float] = {}

    def capture(**kwargs):
        seen["timeout_s"] = kwargs.get("timeout_s")
        return {
            "relationship": "same",
            "reason": "ok",
            "aspect": "none",
            "matched_id": "a",
        }

    monkeypatch.setenv("MATCH_CLASSIFY_TIMEOUT_S", "7.5")
    monkeypatch.setattr(cm, "complete_json", capture)
    cm.classify_claim_match(
        "10%",
        [cm.ClaimCandidate("a", "ten", "10%", 0.9)],
    )
    assert seen.get("timeout_s") == 7.5


def test_classify_rejects_unknown_matched_id(monkeypatch):
    monkeypatch.setattr(
        cm,
        "complete_json",
        lambda *_a, **_k: {
            "relationship": "variant",
            "reason": "percent changed",
            "aspect": "number",
            "matched_id": "not-in-list",
        },
    )
    out = cm.classify_claim_match(
        "15% brain",
        [cm.ClaimCandidate("a", "ten percent", "10%", 0.5)],
    )
    assert out.relationship == "unrelated"