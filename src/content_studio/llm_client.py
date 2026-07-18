"""LLM backend abstraction.

``LLMClient`` is a ``Protocol`` (structural typing, not inheritance) so a
future backend just needs a matching ``generate`` method -- no base class
to subclass, no registry to update. Two implementations ship here:

- ``OllamaLLMClient``: talks to a local Ollama server's HTTP API
  (``/api/generate``) using only the standard library (``urllib``), so this
  repo's only real dependency stays PyYAML.
- ``MockLLMClient``: returns a fixed or callable-computed response. Every
  test in this repo uses this -- never the real Ollama backend.
"""

from __future__ import annotations

import json
import logging
import urllib.error
import urllib.request
from typing import Callable, Optional, Protocol

from content_studio.exceptions import LLMConnectionError, LLMError

logger = logging.getLogger("content_studio.llm_client")


class LLMClient(Protocol):
    def generate(self, prompt: str) -> str:
        """Returns the model's raw text response for ``prompt``. Raises an
        ``LLMError`` subclass on failure -- never returns an empty/partial
        response silently."""
        ...


class OllamaLLMClient:
    """Calls Ollama's ``/api/generate`` endpoint with ``stream=false`` (one
    JSON object back, no SSE parsing needed)."""

    def __init__(
        self,
        model: str = "qwen2.5:14b",
        base_url: str = "http://localhost:11434",
        temperature: float = 0.3,
        timeout_seconds: int = 180,
    ) -> None:
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.temperature = temperature
        self.timeout_seconds = timeout_seconds

    def generate(self, prompt: str) -> str:
        url = f"{self.base_url}/api/generate"
        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "options": {"temperature": self.temperature},
        }
        data = json.dumps(payload).encode("utf-8")
        request = urllib.request.Request(
            url, data=data, headers={"Content-Type": "application/json"}, method="POST"
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout_seconds) as response:
                body = response.read().decode("utf-8")
        except urllib.error.URLError as exc:
            raise LLMConnectionError(
                f"Ollamaに接続できません ({url})。`ollama serve` が起動しているか確認してください: {exc}"
            ) from exc
        except TimeoutError as exc:
            raise LLMConnectionError(f"Ollamaへのリクエストがタイムアウトしました ({self.timeout_seconds}秒): {exc}") from exc

        try:
            parsed = json.loads(body)
        except json.JSONDecodeError as exc:
            raise LLMError(f"Ollamaの応答をJSONとして解釈できません: {exc}") from exc

        text = parsed.get("response", "")
        if not isinstance(text, str) or not text.strip():
            raise LLMError("Ollamaが空の応答を返しました")
        return text


class MockLLMClient:
    """Test/demo double. Either a fixed ``response`` string, or a
    ``responder`` callable(prompt) -> str for tests that need the answer to
    depend on what was asked (e.g. matching content_id from the prompt)."""

    def __init__(
        self,
        response: Optional[str] = None,
        responder: Optional[Callable[[str], str]] = None,
    ) -> None:
        if response is None and responder is None:
            raise ValueError("MockLLMClient needs either response= or responder=")
        self._response = response
        self._responder = responder
        self.prompts_seen: list[str] = []

    def generate(self, prompt: str) -> str:
        self.prompts_seen.append(prompt)
        if self._responder is not None:
            return self._responder(prompt)
        assert self._response is not None
        return self._response
