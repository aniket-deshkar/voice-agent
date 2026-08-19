import logging
from contextlib import asynccontextmanager
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.api.routes import agent, appointments, calls, health, tools, webhooks
from app.core.config import get_settings
from app.core.exceptions import DomainError
from app.core.logging import configure_logging
from app.db.session import build_session_factory, create_schema
from app.integrations.langfuse import LangfuseTelemetry

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    configure_logging(settings.log_level)
    app.state.settings = settings
    app.state.session_factory = build_session_factory(settings)
    app.state.telemetry = LangfuseTelemetry(settings)
    await create_schema(app.state.session_factory)
    try:
        yield
    finally:
        app.state.telemetry.flush()
        await app.state.session_factory.kw["bind"].dispose()


app = FastAPI(
    title="AI Voice Appointment Assistant",
    version="0.1.0",
    description="Local-first APIs for an automated appointment reminder and rescheduling voice assistant.",
    lifespan=lifespan,
)
app.include_router(health.router)
app.include_router(agent.router)
app.include_router(appointments.router)
app.include_router(calls.router)
app.include_router(tools.router)
app.include_router(webhooks.router)


@app.middleware("http")
async def correlate_request(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID") or str(uuid4())
    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    return response


def error_response(request: Request, code: str, message: str, status_code: int) -> JSONResponse:
    request_id = request.headers.get("X-Request-ID") or str(uuid4())
    return JSONResponse(
        status_code=status_code,
        content={"error": {"code": code, "message": message}, "meta": {"request_id": request_id}},
    )


@app.exception_handler(DomainError)
async def domain_error_handler(request: Request, exc: DomainError) -> JSONResponse:
    return error_response(request, exc.code, exc.message, exc.status_code)


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    return error_response(request, "VALIDATION_ERROR", "The request payload is invalid.", 422)


@app.exception_handler(Exception)
async def unhandled_error_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.exception("unhandled_error")
    return error_response(request, "INTERNAL_ERROR", "An unexpected error occurred.", 500)
