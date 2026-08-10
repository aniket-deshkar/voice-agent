from uuid import UUID

from fastapi import APIRouter, Body, Path

from app.api.dependencies import AppointmentServiceDep
from app.schemas.appointment import AppointmentRead
from app.schemas.common import ApiResponse, Meta

router = APIRouter(prefix="/api/v1/tools/appointments", tags=["Voice tools"])


def response(data: AppointmentRead) -> ApiResponse[AppointmentRead]:
    return ApiResponse(data=data, meta=Meta(request_id="00000000-0000-0000-0000-000000000000"))


@router.post("/{appointment_id}/confirm", response_model=ApiResponse[AppointmentRead])
async def confirm_appointment(
    appointment_id: UUID = Path(description="Appointment UUID."), service: AppointmentServiceDep = None
) -> ApiResponse[AppointmentRead]:
    return response(AppointmentRead.model_validate(await service.confirm(appointment_id)))


@router.post("/{appointment_id}/cancel", response_model=ApiResponse[AppointmentRead])
async def cancel_appointment(
    appointment_id: UUID = Path(description="Appointment UUID."), service: AppointmentServiceDep = None
) -> ApiResponse[AppointmentRead]:
    return response(AppointmentRead.model_validate(await service.cancel(appointment_id)))


@router.post("/{appointment_id}/reschedule", response_model=ApiResponse[AppointmentRead])
async def request_reschedule(
    appointment_id: UUID = Path(description="Appointment UUID."),
    note: str | None = Body(default=None, embed=True, max_length=1000),
    service: AppointmentServiceDep = None,
) -> ApiResponse[AppointmentRead]:
    return response(AppointmentRead.model_validate(await service.request_reschedule(appointment_id, note)))


@router.post("/{appointment_id}/callback", response_model=ApiResponse[AppointmentRead])
async def request_callback(
    appointment_id: UUID = Path(description="Appointment UUID."), service: AppointmentServiceDep = None
) -> ApiResponse[AppointmentRead]:
    return response(AppointmentRead.model_validate(await service.request_callback(appointment_id)))
