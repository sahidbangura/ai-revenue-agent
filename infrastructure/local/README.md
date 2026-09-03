# Local infrastructure notes

Docker Compose provides PostgreSQL, Redis, and MinIO for local development.
Application processes (Next.js and FastAPI) run on the host by default.

## Start infrastructure

```bash
docker compose up -d
# or: make infra-up
```

| Service | Host URL | Credentials |
|---------|----------|-------------|
| PostgreSQL | `localhost:5433` | `postgres` / `postgres` |
| Redis | `localhost:6379` | none |
| MinIO API | http://localhost:9000 | `minioadmin` / `minioadmin` |
| MinIO Console | http://localhost:9001 | `minioadmin` / `minioadmin` |

PostgreSQL is published on **host port 5433** (container 5432) so it does not
collide with a locally installed PostgreSQL on 5432.

On first volume init, `infrastructure/local/postgres/init/` creates
`revenue_agent_test` alongside `revenue_agent`. For existing volumes, run:

```bash
make test-db-prepare
```

## Env URLs

```
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5433/revenue_agent
TEST_DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5433/revenue_agent_test
```

Integration tests use `TEST_DATABASE_URL` only and refuse to run against the
app database.