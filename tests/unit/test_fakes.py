import pytest
from fakes import FakeModelClient

from agent_from_scratch.clients import ModelResponse, UserMessage
from agent_from_scratch.events import FinalAnswer


def make_response(text: str) -> ModelResponse:
    return ModelResponse(
        final_answer=FinalAnswer(answer=text, sources=[]),
        tool_requests=[],
        model="fake",
        input_tokens=1,
        output_tokens=1,
    )


async def test_fake_model_client_replays_in_order_records_calls_and_fails_when_exhausted() -> None:
    first, second = make_response("a"), make_response("b")
    fake = FakeModelClient([first, second])
    history = [UserMessage("Hi")]

    assert await fake.generate(history, []) is first
    assert await fake.generate(history, []) is second
    assert fake.calls == [(history, []), (history, [])]
    with pytest.raises(IndexError):
        await fake.generate(history, [])
