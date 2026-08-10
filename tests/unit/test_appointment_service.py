from datetime import datetime
from uuid import uuid4

import pytest

from app.core.exceptions import InvalidStateTransitionError
from app.db.models import AppointmentRecord
from app.domain.enums import AppointmentStatus
from app.schemas.appointment import AppointmentUpdate
from app.services.appointment_service import AppointmentService


class InMemoryAppointments:
    def __init__(self, appointment: AppointmentRecord) -> None:
        self.appointment = appointment

    async def get(self, appointment_id):
        return self.appointment if appointment_id == self.appointment.id else None

    async def save(self, appointment):
        return appointment


def appointment() -> AppointmentRecord:
    return AppointmentRecord(
        id=uuid4(), customer_name="Alex", customer_phone="+15551234567",
        appointment_type="Vehicle Service", scheduled_for=datetime.now(),
        reference="APT-UNIT-001", status=AppointmentStatus.SCHEDULED,
    )


@pytest.mark.asyncio
async def test_scheduled_appointment_can_be_confirmed() -> None:
    record = appointment()
    service = AppointmentService(InMemoryAppointments(record))
    result = await service.update(record.id, AppointmentUpdate(status=AppointmentStatus.CONFIRMED))
    assert result.status == AppointmentStatus.CONFIRMED


@pytest.mark.asyncio
async def test_cancelled_appointment_cannot_be_reopened() -> None:
    record = appointment()
    record.status = AppointmentStatus.CANCELLED
    service = AppointmentService(InMemoryAppointments(record))
    with pytest.raises(InvalidStateTransitionError):
        await service.update(record.id, AppointmentUpdate(status=AppointmentStatus.CONFIRMED))
