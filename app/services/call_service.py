from uuid import UUID

from app.core.exceptions import NotFoundError
from app.db.models import CallRecord
from app.domain.enums import CallStatus
from app.integrations.langfuse import LangfuseTelemetry
from app.integrations.voice import OutboundCallRequest, VoiceProvider
from app.repositories.call_repository import CallRepository
from app.services.appointment_service import AppointmentService


class CallService:
    def __init__(
        self,
        call_repository: CallRepository,
        appointment_service: AppointmentService,
        voice_provider: VoiceProvider,
        telemetry: LangfuseTelemetry,
    ) -> None:
        self.call_repository = call_repository
        self.appointment_service = appointment_service
        self.voice_provider = voice_provider
        self.telemetry = telemetry

    async def start(self, appointment_id: UUID) -> CallRecord:
        appointment = await self.appointment_service.get(appointment_id)
        call = await self.call_repository.add(
            CallRecord(appointment_id=appointment.id, status=CallStatus.QUEUED)
        )
        with self.telemetry.span("outbound-appointment-call", {"call_id": str(call.id)}):
            provider_call_id = await self.voice_provider.create_outbound_call(
                OutboundCallRequest(
                    customer_phone=appointment.customer_phone,
                    customer_name=appointment.customer_name,
                    appointment_id=str(appointment.id),
                    appointment_reference=appointment.reference,
                    appointment_type=appointment.appointment_type,
                    scheduled_for=appointment.scheduled_for.isoformat(),
                )
            )
        call.provider_call_id = provider_call_id
        call.status = CallStatus.INITIATED
        return await self.call_repository.save(call)

    async def get(self, call_id: UUID) -> CallRecord:
        call = await self.call_repository.get(call_id)
        if call is None:
            raise NotFoundError("Call was not found.")
        return call

    async def update_provider_status(
        self, provider_call_id: str, status: CallStatus
    ) -> CallRecord | None:
        call = await self.call_repository.get_by_provider_id(provider_call_id)
        if call is None:
            return None
        call.status = status
        return await self.call_repository.save(call)
