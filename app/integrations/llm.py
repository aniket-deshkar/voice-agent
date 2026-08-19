from collections.abc import Sequence
from typing import Protocol

from app.core.config import Settings
from app.core.exceptions import ProviderError


class LLMProvider(Protocol):
    name: str
    model: str

    async def generate(self, messages: Sequence[dict[str, str]]) -> str: ...


class MockLLMProvider:
    name = "mock"
    model = "deterministic-local"

    async def generate(self, messages: Sequence[dict[str, str]]) -> str:
        latest = next(
            (item["content"] for item in reversed(messages) if item["role"] == "user"), ""
        )
        return f"Local voice-agent response: {latest}".strip()


def build_llm_provider(settings: Settings) -> LLMProvider:
    provider = settings.llm_provider.lower()
    if provider == "mock":
        return MockLLMProvider()
    if provider == "openai":
        from app.integrations.openai import OpenAIProvider

        return OpenAIProvider(settings)
    if provider == "groq":
        from app.integrations.groq import GroqProvider

        return GroqProvider(settings)
    raise ProviderError(f"Unsupported LLM provider: {settings.llm_provider}.")
