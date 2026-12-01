from typing import Any

import httpx

from app.ai_engine.providers.base import BaseLLMProvider
from app.core.config import settings
from app.core.exceptions import LLMError


class OpenAIProvider(BaseLLMProvider):
    """OpenAI Chat Completions API, or any OpenAI-compatible endpoint via OPENAI_BASE_URL."""

    name = "openai"
    supports_json_mode = True

    def __init__(self, api_key: str | None = None, model: str | None = None, base_url: str | None = None):
        self.api_key = api_key or settings.OPENAI_API_KEY
        self.model = model or settings.OPENAI_MODEL
        self.base_url = (base_url or settings.OPENAI_BASE_URL).rstrip("/")

    async def generate_completion(
        self,
        prompt: str,
        system_prompt: str | None = None,
        temperature: float = 0.2,
        json_mode: bool = False,
    ) -> str:
        if not self.api_key:
            raise LLMError(f"No API key configured for the {self.name} provider")

        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        payload: dict[str, Any] = {"model": self.model, "messages": messages, "temperature": temperature}
        if json_mode and self.supports_json_mode:
            payload["response_format"] = {"type": "json_object"}

        try:
            async with httpx.AsyncClient(timeout=settings.LLM_TIMEOUT_SECONDS) as client:
                res = await client.post(
                    f"{self.base_url}/chat/completions",
                    headers={"Authorization": f"Bearer {self.api_key}"},
                    json=payload,
                )
        except httpx.HTTPError as exc:
            raise LLMError(f"Could not reach the {self.name} API: {exc.__class__.__name__}") from exc

        if res.status_code == 429:
            raise LLMError(f"The {self.name} API rate limit was reached. Please retry in a minute.")
        if res.status_code != 200:
            # Never echo the response body: it can contain request details. Status is enough to debug.
            raise LLMError(f"{self.name} request failed with status {res.status_code}")
        try:
            return res.json()["choices"][0]["message"]["content"] or ""
        except (KeyError, IndexError, ValueError) as exc:
            raise LLMError(f"{self.name} returned an unexpected response shape") from exc


class GeminiProvider(OpenAIProvider):
    """Google AI Studio (Gemini) through its OpenAI-compatible Chat Completions endpoint."""

    name = "gemini"
    # Google's compatibility docs don't document `response_format: json_object`, so we don't send it;
    # the prompts demand JSON and extract_json_object tolerates fenced/prose-wrapped output.
    supports_json_mode = False

    def __init__(self, api_key: str | None = None, model: str | None = None, base_url: str | None = None):
        super().__init__(model=model or settings.GEMINI_MODEL, base_url=base_url or settings.GEMINI_BASE_URL)
        # Set explicitly so a missing Gemini key never falls back to (and leaks) OPENAI_API_KEY.
        self.api_key = api_key or settings.GEMINI_API_KEY
