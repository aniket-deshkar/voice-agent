from typing import Generic, TypeVar
from uuid import UUID

from pydantic import BaseModel, Field

T = TypeVar("T")


class Meta(BaseModel):
    request_id: UUID


class ApiResponse(BaseModel, Generic[T]):
    data: T
    meta: Meta


class ErrorDetail(BaseModel):
    code: str
    message: str


class ErrorResponse(BaseModel):
    error: ErrorDetail
    meta: Meta


class Message(BaseModel):
    message: str = Field(description="Human-readable operation result.")
