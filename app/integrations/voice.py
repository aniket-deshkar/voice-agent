from dataclasses import asdict, dataclass
from typing import Protocol
from uuid import uuid4

import httpx

from app.core.config import Settings
from app.core.exceptions import ProviderError


@dataclass(frozen=True)
class OutboundCallRequest:
    customer_phone: str
    customer_name: str
    appointment_id: str
    appointment_reference: str
    appointment_type: str
    scheduled_for: str


class VoiceProvider(Protocol):
    async def create_outbound_call(self, request: OutboundCallRequest) -> str: ...


class MockVoiceProvider:
    """Deterministic local provider used by tests and credential-free demos."""

    async def create_outbound_call(self, request: OutboundCallRequest) -> str:
        return f"mock-{request.appointment_id}-{uuid4().hex[:8]}"


class HttpVoiceProvider:
    """Platform-neutral adapter for a vendor API or a thin vendor gateway.

    The target accepts the normalized request body and returns ``{"call_id": "..."}``.
    Vendor-specific authentication or payload mapping can live in that gateway without
    leaking platform details into the application domain.
    """

    def __init__(self, settings: Settings, client: httpx.AsyncClient | None = None) -> None:
        self.settings = settings
        self.client = client

    async def create_outbound_call(self, request: OutboundCallRequest) -> str:
        if not self.settings.voice_platform_call_url:
            raise ProviderError("The HTTP voice platform call URL is not configured.")
        headers = {"Content-Type": "application/json"}
        if self.settings.voice_platform_api_key:
            headers["Authorization"] = f"Bearer {self.settings.voice_platform_api_key}"
        owns_client = self.client is None
        client = self.client or httpx.AsyncClient(timeout=15.0)
        try:
            response = await client.post(
                self.settings.voice_platform_call_url,
                headers=headers,
                json=asdict(request),
            )
            response.raise_for_status()
            call_id = response.json().get("call_id")
            if not isinstance(call_id, str) or not call_id:
                raise ProviderError("The HTTP voice platform did not return a call identifier.")
            return call_id
        except (httpx.HTTPError, TypeError, ValueError) as exc:
            raise ProviderError("The HTTP voice platform could not initiate the call.") from exc
        finally:
            if owns_client:
                await client.aclose()


def build_voice_provider(settings: Settings) -> VoiceProvider:
    provider = settings.voice_provider.lower()
    if provider == "mock":
        return MockVoiceProvider()
    if provider == "http":
        return HttpVoiceProvider(settings)
    if provider == "vapi":
        from app.integrations.vapi import VapiProvider

        return VapiProvider(settings)
    raise ProviderError(f"Unsupported voice provider: {settings.voice_provider}.")
