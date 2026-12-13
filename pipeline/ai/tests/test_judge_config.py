from ai_layer.judge_config import resolve_judge


def test_ai_judge_env_overrides_key(monkeypatch):
    monkeypatch.delenv("AI_JUDGE", raising=False)
    monkeypatch.delenv("XAI_API_KEY", raising=False)
    monkeypatch.delenv("GROK_API_KEY", raising=False)
    assert resolve_judge() == "offline"

    monkeypatch.setenv("XAI_API_KEY", "x")
    assert resolve_judge() == "grok"

    monkeypatch.setenv("AI_JUDGE", "offline")
    assert resolve_judge() == "offline"