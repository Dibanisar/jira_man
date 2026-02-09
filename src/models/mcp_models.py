"""MCP (Model Context Protocol) response models."""

from datetime import datetime
from typing import Generic, Optional, TypeVar
from pydantic import BaseModel, Field


T = TypeVar('T')


class ErrorDetails(BaseModel):
    """Error details in MCP response."""
    code: str
    message: str
    user_message: str = Field(alias="userMessage")
    retryable: bool = False
    suggestions: list[str] = Field(default_factory=list)


class ResponseMetadata(BaseModel):
    """Metadata for MCP responses."""
    timestamp: datetime = Field(default_factory=datetime.now)
    request_id: str = Field(alias="requestId")
    attempt_number: Optional[int] = Field(None, alias="attemptNumber")


class MCPToolResponse(BaseModel, Generic[T]):
    """Generic MCP tool response."""
    success: bool
    data: Optional[T] = None
    error: Optional[ErrorDetails] = None
    metadata: ResponseMetadata

    @classmethod
    def success_response(cls, data: T, request_id: str) -> "MCPToolResponse[T]":
        """Create a successful response."""
        return cls(
            success=True,
            data=data,
            metadata=ResponseMetadata(request_id=request_id)
        )

    @classmethod
    def error_response(
        cls,
        code: str,
        message: str,
        user_message: str,
        request_id: str,
        retryable: bool = False,
        suggestions: Optional[list[str]] = None
    ) -> "MCPToolResponse[T]":
        """Create an error response."""
        return cls(
            success=False,
            error=ErrorDetails(
                code=code,
                message=message,
                user_message=user_message,
                retryable=retryable,
                suggestions=suggestions or []
            ),
            metadata=ResponseMetadata(request_id=request_id)
        )


class ErrorResponse(BaseModel):
    """Simplified error response model."""
    success: bool = False
    error: ErrorDetails
    metadata: ResponseMetadata
