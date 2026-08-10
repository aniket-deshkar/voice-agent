from uuid import UUID

from app.core.exceptions import InvalidStateTransitionError, NotFoundError
from app.db.models import AppointmentRecord
from app.domain.enums import ALLOWED_APPOINTMENT_TRANSITIONS, AppointmentStatus
from app.repositories.appointment_repository import AppointmentRepository
from app.schemas.appointment import AppointmentCreate, AppointmentUpdate


class AppointmentService:
    def __init__(self, repository: AppointmentRepository) -> None:
        self.repository = repository

    async def create(self, payload: AppointmentCreate) -> AppointmentRecord:
        if await self.repository.get_by_reference(payload.reference):
            raise InvalidStateTransitionError("Appointment reference already exists.")
        return await self.repository.add(AppointmentRecord(**payload.model_dump(), status=AppointmentStatus.SCHEDULED))

    async def get(self, appointment_id: UUID) -> AppointmentRecord:
        appointment = await self.repository.get(appointment_id)
        if appointment is None:
            raise NotFoundError("Appointment was not found.")
        return appointment

    async def update(self, appointment_id: UUID, payload: AppointmentUpdate) -> AppointmentRecord:
        appointment = await self.get(appointment_id)
        if payload.status is not None:
            source, target = AppointmentStatus(appointment.status), payload.status
            if target != source and target not in ALLOWED_APPOINTMENT_TRANSITIONS[source]:
                raise InvalidStateTransitionError(f"Cannot change an appointment from {source.value} to {target.value}.")
            appointment.status = target.value
        if payload.reschedule_note is not None:
            appointment.reschedule_note = payload.reschedule_note
        return await self.repository.save(appointment)

    async def confirm(self, appointment_id: UUID) -> AppointmentRecord:
        return await self.update(appointment_id, AppointmentUpdate(status=AppointmentStatus.CONFIRMED))

    async def cancel(self, appointment_id: UUID) -> AppointmentRecord:
        return await self.update(appointment_id, AppointmentUpdate(status=AppointmentStatus.CANCELLED))

    async def request_reschedule(self, appointment_id: UUID, note: str | None) -> AppointmentRecord:
        return await self.update(appointment_id, AppointmentUpdate(status=AppointmentStatus.RESCHEDULE_REQUESTED, reschedule_note=note))

    async def request_callback(self, appointment_id: UUID) -> AppointmentRecord:
        return await self.update(appointment_id, AppointmentUpdate(status=AppointmentStatus.CALLBACK_REQUESTED))
