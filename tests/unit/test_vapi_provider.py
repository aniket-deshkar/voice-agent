import json

import httpx
import pytest

from app.core.config import Settings
from app.integrations.vapi import OutboundCallRequest, VapiProvider


@pytest.mark.asyncio
async def test_outbound_call_maps_vapi_identifier() -> None:
    async def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/call/phone"
        assert request.headers["Authorization"] == "Bearer vapi-key"
        payload = json.loads(request.content)
        assert payload["customer"]["number"] == "+15551234567"
        return httpx.Response(201, json={"id": "vapi-call-123"})

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler), base_url="https://api.vapi.ai")
    settings = Settings(vapi_api_key="vapi-key", vapi_assistant_id="assistant", vapi_phone_number_id="phone")
    provider = VapiProvider(settings, client)
    request = OutboundCallRequest(
        customer_phone="+15551234567",
        customer_name="Alex",
        appointment_id="appointment-1",
        appointment_reference="APT-TEST-001",
        appointment_type="Vehicle Service",
        scheduled_for="2026-09-15T11:00:00+05:30",
    )

    assert await provider.create_outbound_call(request) == "vapi-call-123"
    await client.aclose()
