"""Job queue interface and in-memory mock."""

from __future__ import annotations

import uuid
from abc import ABC, abstractmethod
from collections import deque
from datetime import UTC, datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.core.config import get_settings


class JobEnvelope(BaseModel):
    """Queued job payload."""

    model_config = ConfigDict(extra="forbid")

    job_id: uuid.UUID = Field(default_factory=uuid.uuid4)
    job_type: str
    payload: dict[str, Any] = Field(default_factory=dict)
    idempotency_key: str | None = None
    enqueued_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class JobQueue(ABC):
    """Abstract background job queue."""

    @abstractmethod
    async def enqueue(self, job: JobEnvelope) -> JobEnvelope:
        """Enqueue a job for background processing."""


class MockJobQueue(JobQueue):
    """In-memory FIFO job queue for tests and local dev."""

    provider_name = "mock"

    def __init__(self) -> None:
        self.jobs: deque[JobEnvelope] = deque()
        self._idempotency_index: dict[str, JobEnvelope] = {}

    async def enqueue(self, job: JobEnvelope) -> JobEnvelope:
        if job.idempotency_key:
            existing = self._idempotency_index.get(job.idempotency_key)
            if existing is not None:
                return existing
            self._idempotency_index[job.idempotency_key] = job
        self.jobs.append(job)
        return job


_mock_job_queue = MockJobQueue()


def get_job_queue() -> JobQueue:
    """Return configured job queue."""
    _ = get_settings()
    return _mock_job_queue


def reset_mock_job_queue() -> None:
    """Reset mock queue state (tests only)."""
    global _mock_job_queue
    _mock_job_queue = MockJobQueue()
