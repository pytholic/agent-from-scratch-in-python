"""Test doubles for the agent's ports."""

from collections import deque
from collections.abc import Sequence

from agent_from_scratch.clients import HistoryItem, ModelClient, ModelResponse, ToolSpec


class FakeModelClient:
    """Replays a prepared list of responses in order and records every call it receives."""

    def __init__(self, responses: list[ModelResponse]) -> None:
        self._responses = deque(responses)
        self.calls: list[tuple[list[HistoryItem], list[ToolSpec]]] = []

    async def generate(
        self, history: Sequence[HistoryItem], tools: Sequence[ToolSpec]
    ) -> ModelResponse:
        self.calls.append((list(history), list(tools)))
        return self._responses.popleft()  # IndexError: the test asked for too many turns


_check: ModelClient = FakeModelClient([])  # pyright verifies the Protocol shape here
