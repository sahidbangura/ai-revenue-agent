# Backend request lifecycle

This guide is an entry point for readers who want to understand one **existing, bounded part** of the AI Revenue Agent backend. It does not present this folder as a standalone project or claim that the whole platform is deployed to customers.

## Problem

An API needs predictable request behavior even when a client sends invalid input, a route raises an exception, or a dependent service becomes unavailable. Standardized failures and request identifiers make debugging easier; request limits and trusted-host configuration add basic protections.

## Suggested reading order

1. [`apps/api/app/main.py`](../apps/api/app/main.py) — application factory, middleware registration, exception handlers, routes.
2. [`apps/api/app/core/config.py`](../apps/api/app/core/config.py) — environment-dependent settings and request limits.
3. [`apps/api/app/core/middleware.py`](../apps/api/app/core/middleware.py) — correlation IDs and declared request-size enforcement.
4. [`apps/api/app/core/errors.py`](../apps/api/app/core/errors.py) — consistent JSON responses for application, HTTP, validation, and unexpected errors.
5. [`apps/api/app/api/health.py`](../apps/api/app/api/health.py) — liveness and database/Redis readiness endpoints.

The full application also has authentication, organization scoping, and business modules. This guide intentionally concentrates on HTTP cross-cutting concerns rather than claiming to explain every module.

## Request flow

- `create_app()` configures FastAPI and registers middleware and exception handlers.
- The size-check middleware examines the **declared** `Content-Length`. If it's too large it returns HTTP 413; a nonnumeric header returns HTTP 400.
- The correlation middleware accepts a nonempty `X-Correlation-Id` supplied by the caller or generates a UUID, stores it on `request.state`, and attaches it to the response.
- The request reaches a route if no earlier middleware rejects it.
- Application errors, FastAPI/Starlette HTTP errors, and request-validation errors are formatted into a consistent response body. `/ready` checks PostgreSQL and Redis and reports HTTP 503 if dependencies are unavailable; `/health` reports liveness.

Example error response shape (illustrative values):

```json
{
  "error": {
    "code": "validation_error",
    "message": "Request validation failed.",
    "details": {"errors": []},
    "correlation_id": "example-request-id"
  }
}
```

## Running locally

Follow the [repository setup instructions](../README.md), including its Python/Node and Docker prerequisites. With dependencies configured, start the backend using `make api-dev`. You can then examine `GET /health`, `GET /ready`, and the OpenAPI document at `/api/v1/openapi.json`. The readiness endpoint depends on database and Redis connectivity. Do not include secrets in public logs or screenshots.

## Tradeoffs and limitations

- **Declared request length is not a complete size limit.** The current middleware only inspects `Content-Length` when present. Requests without the header need streaming/body-size enforcement. A misleading declared length is another reason to enforce actual bytes consumed.
- **Correlation IDs aren't validated for length or format.** An incoming nonempty header is propagated, so a production implementation should consider validation and header bounds.
- **Early middleware responses aren't guaranteed to carry the same correlation ID.** In the current middleware order, size-limit rejection can occur before correlation-ID assignment. Also, the exception helper can generate a new identifier when the request has none. A more robust design would establish one ID at the earliest point in the request lifecycle and carry it through errors.
- **Testing limitations matter.** Unit and mocked-provider tests are useful, but don't by themselves establish production traffic, security posture, or correctness under every transport/concurrency failure.

## Beyond this module

This is an actively developed portfolio platform. Other modules address tenant-scoped data access, RBAC, audit logging, and integrations, but this guide is limited to the request lifecycle above. The original source code, rather than this explanatory document, is the evidence of implementation.
