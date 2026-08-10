from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.domain.enums import CallStatus


class CallCreate(BaseModel):
    appointment_id: UUID = Field(description="Appointment that the outbound call concerns.")


class CallRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    appointment_id: UUID
    provider_call_id: str | None
    status: CallStatus
    created_at: datetime
    updated_at: datetime
