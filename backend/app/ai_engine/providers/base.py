from abc import ABC, abstractmethod
from typing import AsyncGenerator, Dict, Any, Optional


class BaseLLMProvider(ABC):
    """Abstract interface for Large Language Model Providers (Ollama, OpenAI, Anthropic)."""

    @abstractmethod
    async def generate_completion(self, prompt: str, system_prompt: Optional[str] = None, temperature: float = 0.2) -> str:
        """Generate complete LLM response text synchronously."""
        pass

    @abstractmethod
    async def generate_stream(self, prompt: str, system_prompt: Optional[str] = None, temperature: float = 0.2) -> AsyncGenerator[str, None]:
        """Stream LLM response tokens as an async generator."""
        pass
