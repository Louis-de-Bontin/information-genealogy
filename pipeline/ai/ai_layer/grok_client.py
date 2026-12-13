"""xAI chat completions with strict JSON schema output.

Extraction uses grok-4.3. The judge uses grok-4.7 (decision D4).
No web or X search tools are attached: judgments must come from the passages.
"""

from __future__ import annotations

import json
import os
from typing import Any

XAI_BASE_URL = "https://api.x.ai/v1"
DEFAULT_EXTRACT_MODEL = "grok-4.3"
DEFAULT_JUDGE_MODEL = "grok-4.7"


class GrokUnavailable(RuntimeError):
    """The judge cannot call xAI. Callers fall back to the offline judge."""


def api_key() -> str | None:
    return os.environ.get("XAI_API_KEY") or os.environ.get("GROK_API_KEY") or None


def extract_model() -> str:
    return os.environ.get("XAI_EXTRACT_MODEL") or DEFAULT_EXTRACT_MODEL


def judge_model() -> str:
    return os.environ.get("XAI_JUDGE_MODEL") or DEFAULT_JUDGE_MODEL


def complete_json(
    *,
    model: str,
    system: str,
    user: str,
    schema_name: str,
    schema: dict[str, Any],
    max_completion_tokens: int = 4096,
    timeout_s: float | None = None,
) -> dict[str, Any]:
    """One structured chat completion. Raises GrokUnavailable when the key is missing."""
    key = api_key()
    if not key:
        raise GrokUnavailable(
            "XAI_API_KEY is not set. The offline judge produced the graph."
        )

    from openai import APIConnectionError, APIStatusError, APITimeoutError, OpenAI

    client_timeout = 30.0
    if timeout_s is not None:
        client_timeout = float(timeout_s)
    else:
        raw_timeout = os.environ.get("XAI_TIMEOUT_S", "").strip()
        if raw_timeout:
            try:
                client_timeout = float(raw_timeout)
            except ValueError:
                client_timeout = 30.0
    client = OpenAI(
        api_key=key,
        base_url=os.environ.get("XAI_BASE_URL") or XAI_BASE_URL,
        timeout=client_timeout,
    )
    request: dict[str, Any] = {
        "model": model,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        "response_format": {
            "type": "json_schema",
            "json_schema": {
                "name": schema_name,
                "strict": True,
                "schema": schema,
            },
        },
        "max_completion_tokens": max_completion_tokens,
    }

    last_error: Exception | None = None
    for attempt in range(2):  # one retry
        try:
            payload = dict(request)
            if attempt == 0:
                payload["reasoning_effort"] = "low"
            completion = client.chat.completions.create(**payload)
            content = completion.choices[0].message.content or ""
            return json.loads(content)
        except (APITimeoutError, APIConnectionError, APIStatusError, json.JSONDecodeError) as exc:
            last_error = exc
            message = str(exc).lower()
            if "reasoning" in message and attempt == 0:
                continue
            if attempt == 0 and getattr(exc, "status_code", None) in {408, 429, 500, 502, 503}:
                continue
            break
        except Exception as exc:
            # Unknown request fields (reasoning_effort) come back as a generic API error
            # already covered above. Anything else is a single failure.
            last_error = exc
            if "reasoning" in str(exc).lower() and attempt == 0:
                continue
            break

    raise GrokUnavailable(f"Grok call failed: {last_error}")
