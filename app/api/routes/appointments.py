from uuid import UUID

from fastapi import APIRouter, Path, status

from app.api.dependencies import AppointmentServiceDep
from app.schemas.appointment import AppointmentCreate, AppointmentRead, AppointmentUpdate
from app.schemas.common import ApiResponse, Meta

router = APIRouter(prefix="/api/v1/appointments", tags=["Appointments"])


def response(data: AppointmentRead) -> ApiResponse[AppointmentRead]:
    # Middleware replaces this sentinel request id before the response leaves the application.
    return ApiResponse(data=data, meta=Meta(request_id="00000000-0000-0000-0000-000000000000"))


@router.post(
    "",
    response_model=ApiResponse[AppointmentRead],
    status_code=status.HTTP_201_CREATED,
    summary="Create a synthetic appointment",
)
async def create_appointment(payload: AppointmentCreate, service: AppointmentServiceDep) -> ApiResponse[AppointmentRead]:
    return response(AppointmentRead.model_validate(await service.create(payload)))


@router.get(
    "/{appointment_id}",
    response_model=ApiResponse[AppointmentRead],
    summary="Get appointment information for a voice conversation",
)
async def get_appointment(
    appointment_id: UUID = Path(description="Appointment UUID."), service: AppointmentServiceDep = None
) -> ApiResponse[AppointmentRead]:
    return response(AppointmentRead.model_validate(await service.get(appointment_id)))


@router.patch(
    "/{appointment_id}",
    response_model=ApiResponse[AppointmentRead],
    summary="Update an appointment through validated domain transitions",
)
async def update_appointment(
    payload: AppointmentUpdate,
    appointment_id: UUID = Path(description="Appointment UUID."),
    service: AppointmentServiceDep = None,
) -> ApiResponse[AppointmentRead]:
    return response(AppointmentRead.model_validate(await service.update(appointment_id, payload)))
