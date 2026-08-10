from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.domain.enums import AppointmentStatus


class AppointmentCreate(BaseModel):
    customer_name: str = Field(min_length=1, max_length=120, examples=["Alex"])
    customer_phone: str = Field(min_length=7, max_length=32, examples=["+15551234567"])
    appointment_type: str = Field(min_length=1, max_length=120, examples=["Vehicle Service"])
    scheduled_for: datetime = Field(examples=["2026-09-15T11:00:00+05:30"])
    reference: str = Field(min_length=3, max_length=80, examples=["APT-DEMO-001"])


class AppointmentUpdate(BaseModel):
    status: AppointmentStatus | None = None
    reschedule_note: str | None = Field(default=None, max_length=1000)


class AppointmentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    customer_name: str
    customer_phone: str
    appointment_type: str
    scheduled_for: datetime
    reference: str
    status: AppointmentStatus
    reschedule_note: str | None
    created_at: datetime
    updated_at: datetime
