from uuid import UUID

from fastapi import APIRouter, Path, status

from app.api.dependencies import CallServiceDep
from app.schemas.call import CallCreate, CallRead
from app.schemas.common import ApiResponse, Meta

router = APIRouter(prefix="/api/v1/calls", tags=["Calls"])


def response(data: CallRead) -> ApiResponse[CallRead]:
    return ApiResponse(data=data, meta=Meta(request_id="00000000-0000-0000-0000-000000000000"))


@router.post(
    "",
    response_model=ApiResponse[CallRead],
    status_code=status.HTTP_201_CREATED,
    summary="Initiate an outbound appointment reminder call via Vapi",
)
async def create_call(payload: CallCreate, service: CallServiceDep) -> ApiResponse[CallRead]:
    return response(CallRead.model_validate(await service.start(payload.appointment_id)))


@router.get("/{call_id}", response_model=ApiResponse[CallRead], summary="Read a call record")
async def get_call(
    call_id: UUID = Path(description="Application call UUID."), service: CallServiceDep = None
) -> ApiResponse[CallRead]:
    return response(CallRead.model_validate(await service.get(call_id)))
