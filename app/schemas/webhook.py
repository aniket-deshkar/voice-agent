from typing import Any

from pydantic import BaseModel, Field

from app.domain.enums import CallStatus


class VapiWebhook(BaseModel):
    message: dict[str, Any] = Field(description="Vapi callback message payload.")


class NormalizedVoiceWebhook(BaseModel):
    event_id: str = Field(min_length=1, max_length=128)
    event_type: str = Field(default="call.status", min_length=1, max_length=100)
    call_id: str = Field(min_length=1, max_length=128)
    status: CallStatus
