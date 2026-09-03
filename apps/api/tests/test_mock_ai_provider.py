"""Mock AI provider tests."""

import pytest
from app.providers.ai import AiMessage, AiRequest, MockAiProvider


@pytest.mark.asyncio
async def test_mock_ai_provider_is_deterministic() -> None:
    provider = MockAiProvider()
    request = AiRequest(
        messages=[
            AiMessage(role="system", content="You are helpful."),
            AiMessage(role="user", content="What are your hours?"),
        ],
        max_tokens=128,
        temperature=0.0,
    )

    first = await provider.complete(request)
    second = await provider.complete(request)

    assert first.content == second.content
    assert first.trace_id == second.trace_id
    assert first.provider == "mock"
    assert first.content.startswith("mock-response:")
