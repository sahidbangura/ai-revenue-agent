# Revenue Agent API

FastAPI modular monolith backend for Revenue Agent Platform.

## Local Development

```bash
# From repository root
make api-install
make api-dev
```

API runs at http://localhost:8000

- Health: `GET /health`
- Readiness: `GET /ready`
- OpenAPI: `GET /api/v1/openapi.json`

## Module Layout

Each bounded module under `app/modules/` follows:

```
module/
  README.md      # module purpose and planned layers
  __init__.py
  router.py      # FastAPI routes (thin)
  schemas.py     # Pydantic models
  service.py     # business logic + authorization
  repository.py  # tenant-scoped data access
```

P1 includes module placeholders only; business logic begins in P2+.
