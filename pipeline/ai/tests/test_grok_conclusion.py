from ai_layer.engine import build_graph_result
from ai_layer.demo_input import load_demo_exa


def _variant_exa_export():
    exa = load_demo_exa()
    exa["variant_mode"] = True
    exa["focal_claim"] = "Humans use only 10% of their brains"
    exa["variant_claim"] = "Humans use 15% of their brains"
    return exa


def test_grok_conclusion_variant_mode_no_warning(monkeypatch):
    monkeypatch.setenv("XAI_API_KEY", "test-key-stubbed")

    def fake_complete_json(**_kwargs):
        return {
            "assessment": "mixed",
            "summary": "The 15% figure appears as a later mutation of the 10% claim.",
            "unresolved": [],
        }

    monkeypatch.setattr("ai_layer.engine.complete_json", fake_complete_json)
    monkeypatch.setattr("ai_layer.engine.judge_with_grok", lambda mentions, exa, offline: offline)

    result = build_graph_result(_variant_exa_export(), judge="grok")
    assert result.graph.get("conclusion", {}).get("summary")
    assert not any("Grok conclusion failed" in w for w in result.warnings)

