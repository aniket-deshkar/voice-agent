import hashlib
import hmac

from fastapi import APIRouter, Header, HTTPException, Request, status

from app.api.dependencies import WebhookServiceDep
from app.schemas.common import ApiResponse, Message, Meta
from app.schemas.webhook import VapiWebhook

router = APIRouter(prefix="/api/v1/webhooks", tags=["Webhooks"])


@router.post("/vapi", response_model=ApiResponse[Message], summary="Process an idempotent Vapi callback")
async def receive_vapi_webhook(
    request: Request,
    payload: VapiWebhook,
    service: WebhookServiceDep,
    x_vapi_signature: str | None = Header(default=None),
) -> ApiResponse[Message]:
    secret = request.app.state.settings.vapi_webhook_secret
    if secret:
        body = await request.body()
        expected = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
        if x_vapi_signature is None or not hmac.compare_digest(expected, x_vapi_signature):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid Vapi signature.")
    try:
        is_new = await service.process_vapi(payload.message)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    message = "Webhook accepted." if is_new else "Duplicate webhook ignored."
    return ApiResponse(
        data=Message(message=message), meta=Meta(request_id="00000000-0000-0000-0000-000000000000")
    )
