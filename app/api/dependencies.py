from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.db.session import get_session
from app.integrations.llm import LLMProvider, build_llm_provider
from app.integrations.voice import build_voice_provider
from app.repositories.appointment_repository import AppointmentRepository
from app.repositories.call_repository import CallRepository
from app.repositories.webhook_repository import WebhookRepository
from app.services.appointment_service import AppointmentService
from app.services.call_service import CallService
from app.services.webhook_service import WebhookService


async def session_dependency(request: Request) -> AsyncIterator[AsyncSession]:
    factory: async_sessionmaker[AsyncSession] = request.app.state.session_factory
    async for session in get_session(factory):
        yield session


SessionDep = Annotated[AsyncSession, Depends(session_dependency)]


def appointment_service(session: SessionDep) -> AppointmentService:
    return AppointmentService(AppointmentRepository(session))


AppointmentServiceDep = Annotated[AppointmentService, Depends(appointment_service)]


def call_service(request: Request, session: SessionDep) -> CallService:
    return CallService(
        CallRepository(session),
        AppointmentService(AppointmentRepository(session)),
        build_voice_provider(request.app.state.settings),
        request.app.state.telemetry,
    )


CallServiceDep = Annotated[CallService, Depends(call_service)]


def webhook_service(session: SessionDep) -> WebhookService:
    return WebhookService(WebhookRepository(session), CallRepository(session))


WebhookServiceDep = Annotated[WebhookService, Depends(webhook_service)]


def llm_provider(request: Request) -> LLMProvider:
    return build_llm_provider(request.app.state.settings)


LLMProviderDep = Annotated[LLMProvider, Depends(llm_provider)]
