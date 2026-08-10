from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import CallRecord


class CallRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def add(self, call: CallRecord) -> CallRecord:
        self.session.add(call)
        await self.session.commit()
        await self.session.refresh(call)
        return call

    async def get(self, call_id: UUID) -> CallRecord | None:
        return await self.session.get(CallRecord, call_id)

    async def get_by_provider_id(self, provider_call_id: str) -> CallRecord | None:
        from sqlalchemy import select

        result = await self.session.execute(
            select(CallRecord).where(CallRecord.provider_call_id == provider_call_id)
        )
        return result.scalar_one_or_none()

    async def save(self, call: CallRecord) -> CallRecord:
        await self.session.commit()
        await self.session.refresh(call)
        return call
