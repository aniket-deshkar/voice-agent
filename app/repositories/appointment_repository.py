from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import AppointmentRecord


class AppointmentRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def add(self, appointment: AppointmentRecord) -> AppointmentRecord:
        self.session.add(appointment)
        await self.session.commit()
        await self.session.refresh(appointment)
        return appointment

    async def get(self, appointment_id: UUID) -> AppointmentRecord | None:
        return await self.session.get(AppointmentRecord, appointment_id)

    async def get_by_reference(self, reference: str) -> AppointmentRecord | None:
        result = await self.session.execute(select(AppointmentRecord).where(AppointmentRecord.reference == reference))
        return result.scalar_one_or_none()

    async def save(self, appointment: AppointmentRecord) -> AppointmentRecord:
        await self.session.commit()
        await self.session.refresh(appointment)
        return appointment
