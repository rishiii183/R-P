"""Standardized API error types and response schemas."""

from pydantic import BaseModel


class ErrorDetail(BaseModel):
    """Structured error payload matching docs/09_BACKEND_API_CONTRACT.md."""

    code: str
    message: str
    retryable: bool
    request_id: str


class ErrorResponse(BaseModel):
    """Top-level error envelope."""

    error: ErrorDetail


class AppError(Exception):
    """Domain/application error with safe user-facing message."""

    def __init__(
        self,
        *,
        code: str,
        message: str,
        status_code: int = 400,
        retryable: bool = False,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code
        self.retryable = retryable
