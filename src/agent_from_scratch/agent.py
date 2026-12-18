"""Runs the agent loop: calls the model, runs the tools it asks for, and reports each step as an event.

Created by @pytholic on 2026.12.18
"""

import asyncio
import json
import os
import time
from collections.abc import AsyncIterator

from dotenv import load_dotenv

from agent_from_scratch.clients import (
    ModelClient,
    OpenAICompatibleClient,
    SystemMessage,
    ToolOutput,
    ToolRequest,
    UserMessage,
)
from agent_from_scratch.events import Event, LLMCall, Stop, ToolCall, ToolResult, Usage
from agent_from_scratch.tools import ToolRegistry, tool


async def run_agent(
    question: str,
    client: ModelClient,
    registry: ToolRegistry,
    system_prompt: str,
    max_steps: int = 5,
) -> AsyncIterator[Event]:
    """Answers a question by calling the model and its tools until it answers or a limit is hit.

    Every run ends with exactly one `Stop` event. One step is one model call.

    Args:
        question: The user's question.
        client: The model client that makes each call.
        registry: The tools the model can call.
        system_prompt: The instructions sent to the model first.
        max_steps: The most model calls allowed before stopping with `step_limit`.

    Yields:
        `LLMCall`, `ToolCall` and `ToolResult` events as they happen, then a final `Stop`.
    """
    # 1. Start the history with SystemMessage(system_prompt) and UserMessage(question).
    #    Keep a list of every event you yield, for the usage totals in step 7.
    events: list[Event] = []

    history = [SystemMessage(system_prompt), UserMessage(question)]
    tools = registry.schemas()

    # 2. Repeat up to `max_steps` times:
    for _ in range(max_steps):
        #    2a. Time client.generate(history, registry.schemas()) with time.perf_counter().
        #        Wrap the call in try/except Exception. On failure, yield Stop(reason="error",
        #        error=str(e), usage=...), then return.
        try:
            start_time = time.perf_counter()
            response = await client.generate(history, tools)
            duration_ms = (time.perf_counter() - start_time) * 1000
        except Exception as e:
            usage = _make_usage(events)
            yield Stop(reason="error", error=str(e), usage=usage)
            return

        #    2b. Yield LLMCall(model, duration_ms, input_tokens, output_tokens).
        llm_call = LLMCall(
            model=response.model,
            duration_ms=duration_ms,
            input_tokens=response.input_tokens,
            output_tokens=response.output_tokens,
        )
        events.append(llm_call)
        yield llm_call

        #    2c. If the response has tool requests, run each one (step 3), then start the next pass.
        #        Tool requests win over a final_answer when both are present.
        if response.tool_requests:
            # 3. For each tool request, run it with _run_tool and yield its events.
            tool_outputs: list[ToolOutput] = []
            for tool_request in response.tool_requests:
                async for tool_item in _run_tool(tool_request, registry, events):
                    yield tool_item
                    if isinstance(tool_item, ToolResult):
                        tool_outputs.append(ToolOutput(tool_item.call_id, tool_item.content))
            #    3d. Append the ToolRequest, then ToolOutput(call_id, content), to the history.
            history.extend(response.tool_requests)
            history.extend(tool_outputs)
            continue

        #    2d. If there are no tool requests and final_answer is set, yield
        #        Stop(reason="final_answer", final_answer=..., usage=...), then return.
        if not response.tool_requests and response.final_answer is not None:
            yield Stop(
                reason="final_answer",
                final_answer=response.final_answer,
                usage=_make_usage(events),
            )
            return

        #    2e. If there is neither, yield Stop(reason="error", error=..., usage=...), then return.
        yield Stop(
            reason="error",
            error="The model returned no final answer and no tool requests.",
            usage=_make_usage(events),
        )
        return

    # 4. After the last pass with no answer, yield Stop(reason="step_limit", usage=...).
    # 5. Every Stop carries usage built by _make_usage(events) from the events yielded so far.
    yield Stop(reason="step_limit", usage=_make_usage(events))


def _make_usage(events: list[Event]) -> Usage:
    """Totals the model calls, tool calls and tokens in a list of events."""
    llm_calls = [event for event in events if isinstance(event, LLMCall)]
    return Usage(
        llm_calls=len(llm_calls),
        tool_calls=sum(isinstance(event, ToolCall) for event in events),
        input_tokens=sum(call.input_tokens for call in llm_calls),
        output_tokens=sum(call.output_tokens for call in llm_calls),
    )


async def _run_tool(
    tool_request: ToolRequest, registry: ToolRegistry, events: list[Event]
) -> AsyncIterator[ToolCall | ToolResult]:
    """Runs a tool request and yields ToolCall and ToolResult events."""
    #    3a. Parse raw_args with json.loads for the event. If that fails, use
    #        {"_raw": raw_args}. Yield ToolCall(call_id, name, args).
    try:
        args = json.loads(tool_request.raw_args)
    except json.JSONDecodeError:
        args = {"_raw": tool_request.raw_args}

    tool_call = ToolCall(
        call_id=tool_request.call_id,
        name=tool_request.name,
        args=args,
    )
    events.append(tool_call)
    yield tool_call

    #    3b. Time registry.execute(name, raw_args), which returns a ToolExecution.
    start_time = time.perf_counter()
    execution = await registry.execute(tool_request.name, tool_request.raw_args)
    duration_ms = (time.perf_counter() - start_time) * 1000

    #    3c. Yield ToolResult(call_id, name, status, content, duration_ms).
    tool_result = ToolResult(
        call_id=tool_request.call_id,
        name=tool_request.name,
        status=execution.status,
        content=execution.content,
        duration_ms=duration_ms,
    )
    events.append(tool_result)
    yield tool_result


@tool
def _search_docs(query: str) -> str:
    """Searches the documents and returns the matching passages with their chunk ids."""
    return "[chunk-1] Acme Corp reported revenue of 42 million dollars in 2025."


async def _main() -> None:
    """Runs one question against a fake search tool and prints each event."""
    load_dotenv()
    client = OpenAICompatibleClient(
        base_url=os.environ["OPENAI_BASE_URL"],
        api_key=os.environ["OPENAI_API_KEY"],
        model=os.environ["MODEL"],
    )
    events = run_agent(
        question="What was Acme Corp's revenue in 2025?",
        client=client,
        registry=ToolRegistry([_search_docs]),
        system_prompt="Use the search tool to answer. List the chunk ids you used as sources.",
    )
    async for event in events:
        print(event.model_dump_json())  # noqa: T201


if __name__ == "__main__":
    asyncio.run(_main())
