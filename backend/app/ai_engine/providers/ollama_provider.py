from typing import Any

import httpx

from app.ai_engine.providers.base import BaseLLMProvider
from app.core.config import settings
from app.core.exceptions import LLMError


class OllamaProvider(BaseLLMProvider):
    """Self-hosted models served by Ollama (https://ollama.com)."""

    name = "ollama"

    def __init__(self, base_url: str | None = None, model: str | None = None):
        self.base_url = (base_url or settings.OLLAMA_BASE_URL).rstrip("/")
        self.model = model or settings.OLLAMA_MODEL

    async def generate_completion(
        self,
        prompt: str,
        system_prompt: str | None = None,
        temperature: float = 0.2,
        json_mode: bool = False,
    ) -> str:
        payload: dict[str, Any] = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "options": {"temperature": temperature},
        }
        if system_prompt:
            payload["system"] = system_prompt
        if json_mode:
            payload["format"] = "json"

        try:
            async with httpx.AsyncClient(timeout=settings.LLM_TIMEOUT_SECONDS) as client:
                res = await client.post(f"{self.base_url}/api/generate", json=payload)
        except httpx.HTTPError as exc:
            raise LLMError(f"Could not reach Ollama at {self.base_url}: {exc.__class__.__name__}") from exc

        if res.status_code == 404:
            raise LLMError(f"Ollama model '{self.model}' is not available. Run `ollama pull {self.model}`.")
        if res.status_code != 200:
            raise LLMError(f"Ollama request failed with status {res.status_code}")
        return res.json().get("response", "")
