"""Centralized API error types and handlers."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.middleware import get_correlation_id


class ErrorBody(BaseModel):
    """Standard error response body."""

    model_config = ConfigDict(extra="forbid")

    code: str
    message: str
    details: dict[str, Any] = {}
    correlation_id: str


class ErrorResponse(BaseModel):
    """Wrapper matching docs/api-conventions.md."""

    model_config = ConfigDict(extra="forbid")

    error: ErrorBody


class AppError(Exception):
    """Application-level error with HTTP mapping."""

    def __init__(
        self,
        *,
        code: str,
        message: str,
        status_code: int = 400,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code
        self.details = details or {}


def _build_error_response(
    *,
    code: str,
    message: str,
    correlation_id: str,
    details: dict[str, Any] | None = None,
    status_code: int = 400,
) -> JSONResponse:
    payload = ErrorResponse(
        error=ErrorBody(
            code=code,
            message=message,
            details=details or {},
            correlation_id=correlation_id,
        )
    )
    return JSONResponse(status_code=status_code, content=payload.model_dump())


def register_exception_handlers(app: FastAPI) -> None:
    """Register global exception handlers."""

    @app.exception_handler(AppError)
    async def app_error_handler(request: Request, exc: AppError) -> JSONResponse:
        correlation_id = get_correlation_id(request)
        return _build_error_response(
            code=exc.code,
            message=exc.message,
            details=exc.details,
            correlation_id=correlation_id,
            status_code=exc.status_code,
        )

    @app.exception_handler(StarletteHTTPException)
    async def http_exception_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        correlation_id = get_correlation_id(request)
        code = "http_error"
        if exc.status_code == 401:
            code = "unauthenticated"
        elif exc.status_code == 403:
            code = "forbidden"
        elif exc.status_code == 404:
            code = "not_found"
        message = str(exc.detail) if exc.detail else "Request failed"
        return _build_error_response(
            code=code,
            message=message,
            correlation_id=correlation_id,
            status_code=exc.status_code,
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        correlation_id = get_correlation_id(request)
        return _build_error_response(
            code="validation_error",
            message="Request validation failed.",
            details={"errors": exc.errors()},
            correlation_id=correlation_id,
            status_code=422,
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        correlation_id = get_correlation_id(request)
        _ = exc
        return _build_error_response(
            code="internal_error",
            message="An unexpected error occurred.",
            correlation_id=correlation_id,
            status_code=500,
        )


def format_correlation_id(value: UUID | str) -> str:
    """Normalize correlation ID to string."""
    return str(value)
