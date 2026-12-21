"""Writes one JSONL trace line for each agent run.

Created by @pytholic on 2026.12.21
"""

import time
import uuid
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Literal

from pydantic import BaseModel

from agent_from_scratch.events import Event, FinalAnswer, Stop, Usage, make_usage


class TraceRecord(BaseModel, frozen=True):
    """One run as written to the trace file. Readers parse each line into this model."""

    run_id: str
    question: str
    model: str
    events: list[Event]
    stop_reason: Literal["final_answer", "step_limit", "error"]
    error: str | None
    final_answer: FinalAnswer | None
    usage: Usage
    duration_ms: float


@contextmanager
def trace(path: Path, question: str, model: str) -> Iterator[Callable[[Event], None]]:
    """Collects the events of one run and appends one JSON line to `path` when the block ends.

    The line has the keys `run_id`, `question`, `model`, `events`, `stop_reason`, `error`,
    `final_answer`, `usage` and `duration_ms`. The line is written even if the block raises,
    and the exception still propagates.

    Args:
        path: The JSONL file to append to.
        question: The user's question.
        model: The model name.

    Yields:
        A `record` function. Call it with each event the agent yields.
    """
    # 1. Setup: make the run id (uuid.uuid7()), start a time.perf_counter() clock,
    #    and create an empty list of events and an `error` variable set to None.
    run_id = str(uuid.uuid7())
    start = time.perf_counter()
    events: list[Event] = []
    error = None

    # 2. Hand `events.append` to the caller as `record`, inside try/except/finally.
    #    except Exception as e: keep str(e) in `error`, then re-raise.
    try:
        yield events.append
    except Exception as e:
        error = str(e)
        raise

    # 3. In `finally`, build the record:
    #    a. Find the `Stop` event in `events`. Keep the other events for the `events` key.
    #    b. With a `Stop`: take stop_reason, error, final_answer and usage from it.
    #       Without one (the block raised or ended early): stop_reason is "error",
    #       `error` is the exception text or a fixed text, final_answer is None,
    #       and usage is make_usage(events).
    finally:
        duration_ms = (time.perf_counter() - start) * 1000
        stop_event = next((e for e in events if isinstance(e, Stop)), None)
        if stop_event:
            stop_reason = stop_event.reason
            error = stop_event.error
            final_answer = stop_event.final_answer
            usage = stop_event.usage or make_usage(events)
        else:
            stop_reason = "error"
            error = error or "The run ended without a stop event."
            final_answer = None
            usage = make_usage(events)

        record = TraceRecord(
            run_id=run_id,
            question=question,
            model=model,
            events=[e for e in events if not isinstance(e, Stop)],
            stop_reason=stop_reason,
            error=error,
            final_answer=final_answer,
            usage=usage,
            duration_ms=duration_ms,
        )

        # 4. Write it. This is inside `finally`, so a line is written even when the block raised.
        _append_record(path, record)


def _append_record(path: Path, record: TraceRecord) -> None:
    """Appends the record to `path` as one JSON line. Creates missing parent folders."""
    # Create the parent folder, then append record.model_dump_json() and a newline.
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(record.model_dump_json() + "\n")
