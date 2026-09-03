"""AI provider interface and deterministic mock implementation."""

from __future__ import annotations

import hashlib
import json
from abc import ABC, abstractmethod
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.core.config import get_settings


class AiMessage(BaseModel):
    """Single chat message."""

    model_config = ConfigDict(extra="forbid")

    role: str
    content: str


class AiRequest(BaseModel):
    """Provider-agnostic completion request."""

    model_config = ConfigDict(extra="forbid")

    messages: list[AiMessage]
    max_tokens: int = Field(default=512, ge=1, le=8192)
    temperature: float = Field(default=0.0, ge=0.0, le=2.0)
    metadata: dict[str, Any] = Field(default_factory=dict)


class AiResponse(BaseModel):
    """Provider-agnostic completion response."""

    model_config = ConfigDict(extra="forbid")

    content: str
    model: str
    provider: str
    prompt_tokens: int = 0
    completion_tokens: int = 0
    trace_id: str


class AiProvider(ABC):
    """Abstract AI provider."""

    @abstractmethod
    async def complete(self, request: AiRequest) -> AiResponse:
        """Generate a completion for the request."""


class MockAiProvider(AiProvider):
    """Deterministic mock provider for local development and tests."""

    provider_name = "mock"

    async def complete(self, request: AiRequest) -> AiResponse:
        payload = {
            "messages": [message.model_dump() for message in request.messages],
            "max_tokens": request.max_tokens,
            "temperature": request.temperature,
            "metadata": request.metadata,
        }
        digest = hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()
        last_user = next(
            (message.content for message in reversed(request.messages) if message.role == "user"),
            "",
        )
        content = f"mock-response:{digest[:12]}:{last_user[:80]}"
        return AiResponse(
            content=content,
            model="mock-model-v1",
            provider=self.provider_name,
            prompt_tokens=max(1, len(json.dumps(payload)) // 4),
            completion_tokens=len(content) // 4,
            trace_id=digest,
        )


def get_ai_provider() -> AiProvider:
    """Return configured AI provider instance."""
    settings = get_settings()
    if settings.ai_provider == "mock":
        return MockAiProvider()
    raise NotImplementedError(f"AI provider '{settings.ai_provider}' is not implemented in P1")
