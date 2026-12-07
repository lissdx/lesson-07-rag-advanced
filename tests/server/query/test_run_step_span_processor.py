"""Tests of RunStepSpanProcessor: the steps of the observed run, taken from the processor call spans of yapypl."""

import math
import threading
import time
from collections.abc import Iterator, Sequence
from dataclasses import dataclass

import anyio
import pytest
from anyio.lowlevel import current_token
from anyio.streams.memory import MemoryObjectReceiveStream
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from yapypl import CollectorHandler, FeederHandler, Message, Pipeline, PipelineRunError, ProcessorHandler

from rag_advanced.server.query.run_step_span_processor import RunStepSpanProcessor, install_run_step_span_processor
from rag_advanced.server.query.schemas import StageEvent


@dataclass(frozen=True)
class NumberMessage(Message):
    value: int


class NumberFeederHandler(FeederHandler[NumberMessage]):
    """Gives the numbers from 0 to the count, the count left out."""

    def __init__(self, count: int) -> None:
        super().__init__(name="numbers", description="gives the numbers of the test")
        self._count = count

    def produce(self) -> Iterator[NumberMessage]:
        for value in range(self._count):
            yield NumberMessage(value)


class SleepingProcessorHandler(ProcessorHandler[NumberMessage, NumberMessage]):
    """Sleeps for the given time, then passes the number on."""

    def __init__(self, name: str, seconds: float = 0.0) -> None:
        super().__init__(name=name, description="sleeps, then passes the number on")
        self._seconds = seconds

    def handle(self, message: NumberMessage) -> NumberMessage:
        time.sleep(self._seconds)
        return message


class WaitingProcessorHandler(ProcessorHandler[NumberMessage, NumberMessage]):
    """Waits, at most 5 seconds, until the test has received the step before it; records whether it had."""

    def __init__(self, name: str, step_received: threading.Event) -> None:
        super().__init__(name=name, description="waits until the step before it was received")
        self._step_received = step_received
        self.log: list[bool] = []

    def handle(self, message: NumberMessage) -> NumberMessage:
        self.log.append(self._step_received.wait(timeout=5))
        return message


class FailingProcessorHandler(ProcessorHandler[NumberMessage, NumberMessage]):
    """Raises on every message."""

    def __init__(self) -> None:
        super().__init__(name="failing", description="raises")

    def handle(self, message: NumberMessage) -> NumberMessage:
        raise RuntimeError("the step failed")


class NumberCollectorHandler(CollectorHandler[NumberMessage, tuple[int, ...]]):
    """Keeps the numbers it receives."""

    def __init__(self) -> None:
        super().__init__(name="collected", description="keeps the numbers")
        self._values: list[int] = []

    def handle(self, message: NumberMessage) -> None:
        self._values.append(message.value)

    def finish(self) -> tuple[int, ...]:
        return tuple(self._values)


def create_number_pipeline(
    tracer_provider: TracerProvider, processors: Sequence[ProcessorHandler], message_count: int = 1
) -> Pipeline:
    pipeline = Pipeline("numbers", tracer_provider=tracer_provider).add_feeder(NumberFeederHandler(message_count))
    for processor in processors:
        pipeline = pipeline.add_processor(processor)
    return pipeline.add_collector(NumberCollectorHandler())


async def received_stages(receiver: MemoryObjectReceiveStream[StageEvent]) -> list[StageEvent]:
    """Every stage event of a stream whose send side is closed."""
    async with receiver:
        return [stage_event async for stage_event in receiver]


def run_observed(
    run_step_span_processor: RunStepSpanProcessor, pipeline: Pipeline
) -> tuple[list[StageEvent], PipelineRunError | None]:
    """Run the pipeline while the processor observes one run; return the stage events of the run and its error."""

    async def run() -> tuple[list[StageEvent], PipelineRunError | None]:
        sender, receiver = anyio.create_memory_object_stream[StageEvent](math.inf)
        error = None
        with run_step_span_processor.observing(sender, current_token()):
            try:
                await pipeline.run()
            except PipelineRunError as run_error:
                error = run_error
        sender.close()
        return await received_stages(receiver), error

    return anyio.run(run)


@pytest.fixture
def run_step_span_processor() -> RunStepSpanProcessor:
    return RunStepSpanProcessor()


@pytest.fixture
def tracer_provider(run_step_span_processor) -> Iterator[TracerProvider]:
    """A tracer provider of the test's own, not the global one, with the processor."""
    provider = TracerProvider(shutdown_on_exit=False)
    provider.add_span_processor(run_step_span_processor)
    yield provider
    provider.shutdown()


def test_run_step_span_processor_reports_each_processor_call_as_it_ends(run_step_span_processor, tracer_provider):
    step_received = threading.Event()
    waiting_processor = WaitingProcessorHandler("second", step_received)
    pipeline = create_number_pipeline(tracer_provider, [SleepingProcessorHandler("first", 0.05), waiting_processor])

    async def run() -> tuple[StageEvent, StageEvent]:
        sender, receiver = anyio.create_memory_object_stream[StageEvent](math.inf)
        with run_step_span_processor.observing(sender, current_token()):
            async with anyio.create_task_group() as task_group:
                task_group.start_soon(pipeline.run)
                first = await receiver.receive()
                step_received.set()
                second = await receiver.receive()
        sender.close()
        receiver.close()
        return first, second

    first, second = anyio.run(run)

    assert first.name == "first"
    assert first.duration_ms >= 50
    assert second.name == "second"
    assert waiting_processor.log == [True]


def test_run_step_span_processor_passes_over_feeder_and_collector_calls(run_step_span_processor, tracer_provider):
    processors = [SleepingProcessorHandler("first"), SleepingProcessorHandler("second")]
    pipeline = create_number_pipeline(tracer_provider, processors, message_count=2)

    stages, error = run_observed(run_step_span_processor, pipeline)

    assert error is None
    assert sorted(stage.name for stage in stages) == ["first", "first", "second", "second"]


def test_run_step_span_processor_passes_over_a_failed_processor_call(run_step_span_processor, tracer_provider):
    pipeline = create_number_pipeline(tracer_provider, [SleepingProcessorHandler("first"), FailingProcessorHandler()])

    stages, error = run_observed(run_step_span_processor, pipeline)

    assert isinstance(error, PipelineRunError)
    assert [stage.name for stage in stages] == ["first"]


def test_run_step_span_processor_reports_nothing_while_no_run_is_observed(run_step_span_processor, tracer_provider):
    pipeline = create_number_pipeline(tracer_provider, [SleepingProcessorHandler("first")])

    async def run() -> list[StageEvent]:
        sender, receiver = anyio.create_memory_object_stream[StageEvent](math.inf)
        with run_step_span_processor.observing(sender, current_token()):
            pass
        await pipeline.run()
        sender.close()
        return await received_stages(receiver)

    assert anyio.run(run) == []


def test_run_step_span_processor_gives_the_steps_to_the_run_that_began_observing_last(
    run_step_span_processor, tracer_provider
):
    async def run() -> tuple[list[str], list[str]]:
        earlier_sender, earlier_receiver = anyio.create_memory_object_stream[StageEvent](math.inf)
        later_sender, later_receiver = anyio.create_memory_object_stream[StageEvent](math.inf)
        event_loop_token = current_token()
        with run_step_span_processor.observing(earlier_sender, event_loop_token):
            with run_step_span_processor.observing(later_sender, event_loop_token):
                await create_number_pipeline(tracer_provider, [SleepingProcessorHandler("while-both")]).run()
            await create_number_pipeline(tracer_provider, [SleepingProcessorHandler("after-the-later")]).run()
        earlier_sender.close()
        later_sender.close()
        earlier_stages = await received_stages(earlier_receiver)
        later_stages = await received_stages(later_receiver)
        return [stage.name for stage in earlier_stages], [stage.name for stage in later_stages]

    earlier_names, later_names = anyio.run(run)

    assert earlier_names == []
    assert later_names == ["while-both"]


def end_processor_span(tracer: trace.Tracer, handler_name: str) -> None:
    """Start and end one span with yapypl's attributes of a processor call."""
    attributes = {"yapypl.handler.role": "processor", "yapypl.handler.name": handler_name}
    with tracer.start_as_current_span(f"processor {handler_name}", attributes=attributes):
        pass


def test_run_step_span_processor_install_returns_the_one_processor_of_the_global_provider():
    run_step_span_processor = install_run_step_span_processor()

    async def run() -> list[StageEvent]:
        sender, receiver = anyio.create_memory_object_stream[StageEvent](math.inf)
        with run_step_span_processor.observing(sender, current_token()):
            await anyio.to_thread.run_sync(end_processor_span, trace.get_tracer("test"), "global-check")
        sender.close()
        return await received_stages(receiver)

    assert install_run_step_span_processor() is run_step_span_processor
    assert [stage.name for stage in anyio.run(run)] == ["global-check"]
