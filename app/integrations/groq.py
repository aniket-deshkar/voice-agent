from collections.abc import Sequence

import httpx

from app.core.config import Settings
from app.core.exceptions import ProviderError


class GroqProvider:
    """Isolated Groq Chat Completions client for app-owned LLM tasks."""

    endpoint = "https://api.groq.com/openai/v1/chat/completions"
    name = "groq"

    def __init__(self, settings: Settings, client: httpx.AsyncClient | None = None) -> None:
        self.settings = settings
        self.client = client
        self.model = settings.groq_model

    async def generate(self, messages: Sequence[dict[str, str]]) -> str:
        if not self.settings.groq_api_key:
            raise ProviderError("Groq is not configured.")
        owns_client = self.client is None
        client = self.client or httpx.AsyncClient(timeout=15.0)
        try:
            response = await client.post(
                self.endpoint,
                headers={"Authorization": f"Bearer {self.settings.groq_api_key}"},
                json={
                    "model": self.settings.groq_model,
                    "messages": list(messages),
                    "temperature": 0.2,
                },
            )
            response.raise_for_status()
            content = response.json()["choices"][0]["message"]["content"]
            if not isinstance(content, str):
                raise ProviderError("Groq returned an invalid response.")
            return content
        except (httpx.HTTPError, KeyError, IndexError, TypeError) as exc:
            raise ProviderError("Groq could not complete the request.") from exc
        finally:
            if owns_client:
                await client.aclose()
