"""Resolve which judge backs a run (AI_JUDGE env overrides key heuristics)."""

from __future__ import annotations

import os

from ai_layer.grok_client import api_key


def resolve_judge(explicit: str | None = None) -> str:
    env = os.environ.get("AI_JUDGE", "").strip().lower()
    if env in {"offline", "grok"}:
        return env
    if explicit and explicit.strip().lower() in {"offline", "grok"}:
        return explicit.strip().lower()
    return "grok" if api_key() else "offline"