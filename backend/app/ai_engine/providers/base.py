from abc import ABC, abstractmethod


class BaseLLMProvider(ABC):
    """Interface every LLM backend implements."""

    name: str
    model: str

    @abstractmethod
    async def generate_completion(
        self,
        prompt: str,
        system_prompt: str | None = None,
        temperature: float = 0.2,
        json_mode: bool = False,
    ) -> str:
        """Return the full completion text. When json_mode is set, the provider should constrain
        output to a single JSON object if the backend supports it. Raises LLMError on failure."""

    @property
    def model_id(self) -> str:
        return f"{self.name}:{self.model}"
