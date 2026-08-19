from typing import Literal

from pydantic import BaseModel, Field


class AgentMessage(BaseModel):
    role: Literal["system", "user", "assistant", "developer"]
    content: str = Field(min_length=1, max_length=20_000)


class AgentRequest(BaseModel):
    messages: list[AgentMessage] = Field(min_length=1, max_length=100)


class AgentResponse(BaseModel):
    content: str
    provider: str
    model: str
