"""Ask the language model for a JSON answer."""

from __future__ import annotations

import json
import os
from typing import Any, Protocol

from groq import Groq

DEFAULT_MODEL = "openai/gpt-oss-120b"


class AsksForJson(Protocol):
    def __call__(self, instructions: str, payload: dict[str, Any]) -> dict[str, Any]: ...


class GroqModel:
    def __init__(self) -> None:
        # Reads GROQ_API_KEY. The client retries dropped connections, rate limits and server errors.
        self.client = Groq(timeout=35, max_retries=3)
        self.name = os.environ.get("NEWSFINDR_MODEL", DEFAULT_MODEL)

    def __call__(self, instructions: str, payload: dict[str, Any]) -> dict[str, Any]:
        reply = self.client.chat.completions.create(
            model=self.name,
            messages=[
                {"role": "system", "content": f"{instructions} Return a valid JSON object."},
                {"role": "user", "content": json.dumps(payload, ensure_ascii=False)},
            ],
            response_format={"type": "json_object"},
            temperature=0.2,
            max_completion_tokens=1800,
            reasoning_effort="low",
        )
        answer = json.loads(reply.choices[0].message.content or "{}")
        return answer if isinstance(answer, dict) else {}
