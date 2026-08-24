from typing import AsyncGenerator, Optional
import httpx
from app.core.config import settings
from app.ai_engine.providers.base import BaseLLMProvider


class OpenAIProvider(BaseLLMProvider):
    """OpenAI / Compatible API LLM Provider implementation for production fallback."""

    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None):
        self.api_key = api_key or settings.OPENAI_API_KEY
        self.model = model or settings.OPENAI_MODEL
        self.base_url = "https://api.openai.com/v1"

    async def generate_completion(self, prompt: str, system_prompt: Optional[str] = None, temperature: float = 0.2) -> str:
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
        }

        async with httpx.AsyncClient(timeout=120.0) as client:
            res = await client.post(f"{self.base_url}/chat/completions", headers=headers, json=payload)
            if res.status_code != 200:
                raise RuntimeError(f"OpenAI API request failed ({res.status_code}): {res.text}")
            return res.json()["choices"][0]["message"]["content"]

    async def generate_stream(self, prompt: str, system_prompt: Optional[str] = None, temperature: float = 0.2) -> AsyncGenerator[str, None]:
        # Fallback completion yield if streaming not configured
        res = await self.generate_completion(prompt, system_prompt=system_prompt, temperature=temperature)
        yield res
