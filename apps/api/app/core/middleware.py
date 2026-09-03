"""HTTP middleware for correlation IDs and request limits."""

from __future__ import annotations

import uuid
from collections.abc import Callable

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

CORRELATION_ID_STATE_KEY = "correlation_id"


def get_correlation_id(request: Request) -> str:
    """Return correlation ID stored on the request."""
    value = getattr(request.state, CORRELATION_ID_STATE_KEY, None)
    if value is None:
        return str(uuid.uuid4())
    return str(value)


class CorrelationIdMiddleware(BaseHTTPMiddleware):
    """Assign or propagate correlation IDs for each request."""

    def __init__(self, app: Callable, *, header_name: str) -> None:
        super().__init__(app)
        self.header_name = header_name

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        incoming = request.headers.get(self.header_name)
        correlation_id = incoming.strip() if incoming else str(uuid.uuid4())
        request.state.correlation_id = correlation_id

        response = await call_next(request)
        response.headers[self.header_name] = correlation_id
        return response


class RequestSizeLimitMiddleware(BaseHTTPMiddleware):
    """Reject requests exceeding configured body size."""

    def __init__(self, app: Callable, *, max_body_bytes: int) -> None:
        super().__init__(app)
        self.max_body_bytes = max_body_bytes

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        content_length = request.headers.get("content-length")
        if content_length is not None:
            try:
                if int(content_length) > self.max_body_bytes:
                    return Response(status_code=413, content="Request entity too large")
            except ValueError:
                return Response(status_code=400, content="Invalid Content-Length")
        return await call_next(request)
