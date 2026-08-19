import hashlib
import hmac

from fastapi import APIRouter, Header, HTTPException, Path, Request, status

from app.api.dependencies import WebhookServiceDep
from app.schemas.common import ApiResponse, Message, Meta
from app.schemas.webhook import NormalizedVoiceWebhook, VapiWebhook

router = APIRouter(prefix="/api/v1/webhooks", tags=["Webhooks"])


def verify_signature(body: bytes, secret: str | None, signature: str | None) -> None:
    if not secret:
        return
    expected = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    if signature is None or not hmac.compare_digest(expected, signature):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid signature.")


@router.post(
    "/vapi", response_model=ApiResponse[Message], summary="Process an idempotent Vapi callback"
)
async def receive_vapi_webhook(
    request: Request,
    payload: VapiWebhook,
    service: WebhookServiceDep,
    x_vapi_signature: str | None = Header(default=None),
) -> ApiResponse[Message]:
    secret = request.app.state.settings.vapi_webhook_secret
    verify_signature(await request.body(), secret, x_vapi_signature)
    try:
        is_new = await service.process_vapi(payload.message)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)
        ) from exc
    message = "Webhook accepted." if is_new else "Duplicate webhook ignored."
    return ApiResponse(
        data=Message(message=message), meta=Meta(request_id="00000000-0000-0000-0000-000000000000")
    )


@router.post(
    "/platform/{provider}",
    response_model=ApiResponse[Message],
    summary="Process a normalized callback from any voice platform",
)
async def receive_platform_webhook(
    request: Request,
    payload: NormalizedVoiceWebhook,
    service: WebhookServiceDep,
    provider: str = Path(pattern=r"^[a-z0-9][a-z0-9_-]{0,29}$"),
    x_voice_signature: str | None = Header(default=None),
) -> ApiResponse[Message]:
    verify_signature(
        await request.body(), request.app.state.settings.voice_webhook_secret, x_voice_signature
    )
    is_new = await service.process(
        provider, payload.event_id, payload.event_type, payload.call_id, payload.status
    )
    message = "Webhook accepted." if is_new else "Duplicate webhook ignored."
    return ApiResponse(
        data=Message(message=message),
        meta=Meta(request_id="00000000-0000-0000-0000-000000000000"),
    )
