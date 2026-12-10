from unittest.mock import AsyncMock

import pytest
from pytest_mock import MockerFixture

from agent_from_scratch.clients import OpenAICompatibleClient


@pytest.fixture
def parse_mock(mocker: MockerFixture) -> AsyncMock:
    """Patches `AsyncOpenAI` and returns the mock behind `responses.parse`."""
    async_openai = mocker.patch("agent_from_scratch.clients.AsyncOpenAI")
    parse = mocker.AsyncMock()
    async_openai.return_value.responses.parse = parse
    return parse


@pytest.fixture
def client(parse_mock: AsyncMock) -> OpenAICompatibleClient:
    return OpenAICompatibleClient(base_url="http://test", api_key="test-key", model="test-model")
