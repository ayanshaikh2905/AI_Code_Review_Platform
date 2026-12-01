from app.ai_engine.providers.base import BaseLLMProvider
from app.ai_engine.providers.ollama_provider import OllamaProvider
from app.ai_engine.providers.openai_provider import GeminiProvider, OpenAIProvider
from app.core.config import settings


def get_llm_provider() -> BaseLLMProvider:
    """Return the configured LLM provider (falls back to Ollama when OpenAI has no key)."""
    if settings.active_llm_provider == "openai":
        return OpenAIProvider()
    if settings.active_llm_provider == "gemini":
        return GeminiProvider()
    return OllamaProvider()


__all__ = ["BaseLLMProvider", "GeminiProvider", "OllamaProvider", "OpenAIProvider", "get_llm_provider"]
