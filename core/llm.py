"""
CODEX LLM Provider
Groq only — llama-3.3-70b-versatile.
Streaming and non-streaming interfaces.
"""

from __future__ import annotations
import logging
from typing import Iterator

logger = logging.getLogger(__name__)

GROQ_MODEL = "llama-3.3-70b-versatile"


class LLMProvider:
    def __init__(self, api_key: str):
        from groq import Groq
        self._client = Groq(api_key=api_key)
        self.provider = "groq"

    def complete(self, system: str, user: str, max_tokens: int = 2048) -> str:
        response = self._client.chat.completions.create(
            model=GROQ_MODEL,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            max_tokens=max_tokens,
            temperature=0.2,
        )
        return response.choices[0].message.content or ""

    def stream(self, system: str, user: str, max_tokens: int = 2048) -> Iterator[str]:
        stream = self._client.chat.completions.create(
            model=GROQ_MODEL,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            max_tokens=max_tokens,
            temperature=0.2,
            stream=True,
        )
        for chunk in stream:
            delta = chunk.choices[0].delta.content
            if delta:
                yield delta
