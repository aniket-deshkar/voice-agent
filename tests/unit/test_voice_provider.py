import json

import httpx
import pytest

from app.core.config import Settings
from app.integrations.voice import HttpVoiceProvider, OutboundCallRequest


@pytest.mark.asyncio
async def test_http_voice_provider_uses_normalized_contract() -> None:
    async def handler(request: httpx.Request) -> httpx.Response:
        assert request.headers["Authorization"] == "Bearer platform-key"
        payload = json.loads(request.content)
        assert payload["appointment_reference"] == "APT-001"
        return httpx.Response(201, json={"call_id": "vendor-call-123"})

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    settings = Settings(
        voice_platform_call_url="https://voice.example.test/calls",
        voice_platform_api_key="platform-key",
    )
    provider = HttpVoiceProvider(settings, client)
    request = OutboundCallRequest(
        customer_phone="+15551234567",
        customer_name="Alex",
        appointment_id="appointment-1",
        appointment_reference="APT-001",
        appointment_type="Vehicle Service",
        scheduled_for="2026-09-15T11:00:00+05:30",
    )

    assert await provider.create_outbound_call(request) == "vendor-call-123"
    await client.aclose()
