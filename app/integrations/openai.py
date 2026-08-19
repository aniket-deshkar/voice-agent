from collections.abc import Sequence
from typing import Any

import httpx

from app.core.config import Settings
from app.core.exceptions import ProviderError


class OpenAIProvider:
    """OpenAI Responses API adapter used by the platform-neutral agent endpoint."""

    name = "openai"
    endpoint = "https://api.openai.com/v1/responses"

    def __init__(self, settings: Settings, client: httpx.AsyncClient | None = None) -> None:
        self.settings = settings
        self.client = client
        self.model = settings.openai_model

    async def generate(self, messages: Sequence[dict[str, str]]) -> str:
        if not self.settings.openai_api_key:
            raise ProviderError(
                "OpenAI is not configured. Set OPENAI_API_KEY or use LLM_PROVIDER=mock."
            )
        owns_client = self.client is None
        client = self.client or httpx.AsyncClient(timeout=30.0)
        try:
            response = await client.post(
                self.endpoint,
                headers={"Authorization": f"Bearer {self.settings.openai_api_key}"},
                json={
                    "model": self.model,
                    "input": list(messages),
                    "reasoning": {"effort": self.settings.openai_reasoning_effort},
                },
            )
            response.raise_for_status()
            content = self._output_text(response.json())
            if not content:
                raise ProviderError("OpenAI returned an empty response.")
            return content
        except (httpx.HTTPError, TypeError, ValueError, KeyError) as exc:
            raise ProviderError("OpenAI could not complete the request.") from exc
        finally:
            if owns_client:
                await client.aclose()

    @staticmethod
    def _output_text(payload: dict[str, Any]) -> str:
        if isinstance(payload.get("output_text"), str):
            return payload["output_text"].strip()
        parts: list[str] = []
        for item in payload.get("output", []):
            if not isinstance(item, dict):
                continue
            for content in item.get("content", []):
                if isinstance(content, dict) and content.get("type") == "output_text":
                    text = content.get("text")
                    if isinstance(text, str):
                        parts.append(text)
        return "\n".join(parts).strip()
