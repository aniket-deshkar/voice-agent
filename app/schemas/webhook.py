from typing import Any

from pydantic import BaseModel, Field


class VapiWebhook(BaseModel):
    message: dict[str, Any] = Field(description="Vapi callback message payload.")
