# AI Revenue Agent

A multi-tenant backend platform for lead intake, qualification, scheduling, follow-up, and escalation, designed around explicit tenant boundaries, authorization, reliable provider workflows, and testable external integrations.

## Focused backend code walkthrough

For a quick look at an existing, understandable piece of this system, see the [backend request lifecycle guide](docs/backend-request-lifecycle.md). It links to FastAPI application setup, middleware, structured errors, settings, and health checks, and documents implementation limitations.

## Architecture

```
Next.js
  → FastAPI
  → Authentication / RBAC
  → Domain Services
  → PostgreSQL / Redis / Jobs
  → Provider Interfaces
```

Providers:

- AI
- SMS
- Calendar
- Storage
- Jobs

Cross-cutting:

- tenant isolation
- audit logging
- correlation IDs
- idempotency

The application is a shared system with **logical** tenant boundaries. It is not database-per-tenant or schema-per-tenant.

## Engineering Properties

- logical tenant boundaries
- tenant-scoped data access
- centralized RBAC
- refresh-token rotation
- append-only audit log
- correlation IDs
- idempotent workflows
- provider abstractions
- deterministic mocks

## Provider Architecture

AI, SMS, calendar, storage, and jobs sit behind provider interfaces. Application and domain logic talk to those interfaces rather than embedding vendor SDKs in workflow code. Deterministic mock implementations exist so tests and local development do not require live providers. That does not claim production vendors have been swapped.

## Reliability

External providers can fail, retry, or deliver the same work more than once. Where implemented, idempotency checks whether an operation was already recorded before repeating side effects, then persists the result so a retry can return safely. This is retry-safe behavior, not exactly-once processing.

## Testing

Verified in this tree:

- backend unit tests
- deterministic provider mocks
- frontend TypeScript validation (`tsc --noEmit`)
- CI quality gates (GitHub Actions)

Coverage percentages are not published.

## Local Development

Copy environment placeholders. Do not commit `.env` or `apps/web/.env.local`.

```bash
cp .env.example .env
cp apps/web/.env.example apps/web/.env.local
docker compose up -d
make setup
make test-db-prepare
make api-dev
make web-dev
```

Prerequisites: Node.js 20+, Python 3.12+, Docker Desktop. Postgres is mapped to host port **5433**. See `.env.example` for variable names only.

## Repository Structure

```
apps/api          FastAPI API, Alembic migrations, backend tests
apps/web          Next.js application surface
packages/         Shared types
infrastructure/   Local Docker volume notes (data dirs are gitignored)
docs/             Architecture notes
.github/workflows CI
docker-compose.yml
Makefile
```

## Current State

The platform is under active development. Local and CI environments are designed to run without live vendor accounts. This repository is not a claim of commercial scale, production traffic, or customer counts.

License intent is not set.
