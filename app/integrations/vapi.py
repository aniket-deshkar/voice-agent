from typing import Any

import httpx

from app.core.config import Settings
from app.core.exceptions import ProviderError
from app.integrations.voice import OutboundCallRequest


class VapiProvider:
    base_url = "https://api.vapi.ai"

    def __init__(self, settings: Settings, client: httpx.AsyncClient | None = None) -> None:
        self.settings, self.client = settings, client

    async def create_outbound_call(self, request: OutboundCallRequest) -> str:
        if not all(
            [
                self.settings.vapi_api_key,
                self.settings.vapi_assistant_id,
                self.settings.vapi_phone_number_id,
            ]
        ):
            raise ProviderError("Vapi outbound calling is not configured.")
        payload: dict[str, Any] = {
            "assistantId": self.settings.vapi_assistant_id,
            "phoneNumberId": self.settings.vapi_phone_number_id,
            "customer": {"number": request.customer_phone, "name": request.customer_name},
            "assistantOverrides": {
                "variableValues": {
                    "appointment_id": request.appointment_id,
                    "appointment_reference": request.appointment_reference,
                    "appointment_type": request.appointment_type,
                    "scheduled_for": request.scheduled_for,
                }
            },
        }
        owns_client = self.client is None
        client = self.client or httpx.AsyncClient(base_url=self.base_url, timeout=15.0)
        try:
            response = await client.post(
                "/call/phone",
                headers={"Authorization": f"Bearer {self.settings.vapi_api_key}"},
                json=payload,
            )
            response.raise_for_status()
            call_id = response.json().get("id")
            if not isinstance(call_id, str):
                raise ProviderError("Vapi did not return a call identifier.")
            return call_id
        except httpx.HTTPError as exc:
            raise ProviderError("Vapi could not initiate the outbound call.") from exc
        finally:
            if owns_client:
                await client.aclose()
