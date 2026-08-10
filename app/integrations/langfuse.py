import logging
from contextlib import nullcontext
from typing import Any, ContextManager

from app.core.config import Settings

logger = logging.getLogger(__name__)


class LangfuseTelemetry:
    """Best-effort observability; a telemetry outage never blocks an appointment operation."""

    def __init__(self, settings: Settings) -> None:
        self.client: Any | None = None
        if settings.langfuse_enabled:
            try:
                from langfuse import Langfuse

                self.client = Langfuse(
                    public_key=settings.langfuse_public_key,
                    secret_key=settings.langfuse_secret_key,
                    base_url=settings.langfuse_host,
                )
            except Exception:  # Telemetry setup is deliberately non-critical.
                logger.warning("langfuse_initialization_failed", extra={"request_id": "startup"})

    def span(self, name: str, metadata: dict[str, str]) -> ContextManager[Any]:
        if self.client is None:
            return nullcontext()
        try:
            return self.client.start_as_current_observation(as_type="span", name=name, metadata=metadata)
        except Exception:
            logger.warning("langfuse_span_start_failed", extra={"request_id": "telemetry"})
            return nullcontext()

    def flush(self) -> None:
        if self.client is not None:
            try:
                self.client.flush()
            except Exception:
                logger.warning("langfuse_flush_failed", extra={"request_id": "shutdown"})
