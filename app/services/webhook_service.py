import hashlib
from typing import Any

from app.db.models import WebhookEventRecord
from app.domain.enums import CallStatus
from app.repositories.call_repository import CallRepository
from app.repositories.webhook_repository import WebhookRepository


class WebhookService:
    """Maps provider payloads at the boundary and records every event idempotently."""

    def __init__(self, webhooks: WebhookRepository, calls: CallRepository) -> None:
        self.webhooks = webhooks
        self.calls = calls

    async def process(
        self,
        provider: str,
        event_id: str,
        event_type: str,
        provider_call_id: str,
        status: CallStatus | None,
    ) -> bool:
        is_new = await self.webhooks.record_once(
            WebhookEventRecord(
                provider=provider,
                provider_event_id=hashlib.sha256(f"{provider}:{event_id}".encode()).hexdigest(),
                event_type=event_type,
            )
        )
        if not is_new:
            return False
        if status is not None:
            record = await self.calls.get_by_provider_id(provider_call_id)
            if record:
                record.status = status
                await self.calls.save(record)
        return True

    async def process_vapi(self, message: dict[str, Any]) -> bool:
        event_type = str(message.get("type", "unknown"))
        event_id = str(message.get("id") or message.get("timestamp") or "")
        if not event_id:
            raise ValueError("Vapi webhook message is missing an event identifier.")
        call = message.get("call")
        if not isinstance(call, dict):
            return await self.process("vapi", event_id, event_type, event_id, None)
        provider_call_id = call.get("id")
        provider_status = call.get("status")
        if not isinstance(provider_call_id, str) or not isinstance(provider_status, str):
            return await self.process("vapi", event_id, event_type, event_id, None)
        status_map = {
            "queued": CallStatus.QUEUED,
            "ringing": CallStatus.INITIATED,
            "in-progress": CallStatus.IN_PROGRESS,
            "ended": CallStatus.ENDED,
            "failed": CallStatus.FAILED,
        }
        status = status_map.get(provider_status)
        return await self.process("vapi", event_id, event_type, provider_call_id, status)
