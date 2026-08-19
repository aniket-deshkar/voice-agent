import json

import httpx
import pytest

from app.core.config import Settings
from app.integrations.openai import OpenAIProvider


@pytest.mark.asyncio
async def test_openai_provider_uses_luna_responses_api() -> None:
    async def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/v1/responses"
        assert request.headers["Authorization"] == "Bearer test-key"
        payload = json.loads(request.content)
        assert payload["model"] == "gpt-5.6-luna"
        assert payload["reasoning"] == {"effort": "low"}
        return httpx.Response(
            200,
            json={"output": [{"content": [{"type": "output_text", "text": "Confirmed."}]}]},
        )

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    provider = OpenAIProvider(Settings(openai_api_key="test-key"), client)

    assert await provider.generate([{"role": "user", "content": "Confirm it"}]) == "Confirmed."
    await client.aclose()
