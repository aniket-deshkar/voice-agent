from fastapi import APIRouter

from app.api.dependencies import LLMProviderDep
from app.schemas.agent import AgentRequest, AgentResponse
from app.schemas.common import ApiResponse, Meta

router = APIRouter(prefix="/api/v1/agent", tags=["Agent"])


@router.post(
    "/respond",
    response_model=ApiResponse[AgentResponse],
    summary="Generate a platform-neutral voice-agent response",
)
async def respond(payload: AgentRequest, provider: LLMProviderDep) -> ApiResponse[AgentResponse]:
    messages = [message.model_dump() for message in payload.messages]
    content = await provider.generate(messages)
    return ApiResponse(
        data=AgentResponse(content=content, provider=provider.name, model=provider.model),
        meta=Meta(request_id="00000000-0000-0000-0000-000000000000"),
    )
