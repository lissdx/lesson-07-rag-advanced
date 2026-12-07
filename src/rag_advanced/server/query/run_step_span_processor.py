"""RunStepSpanProcessor: the steps of the observed run, from the processor call spans of yapypl's trace.

The server installs it once, when it starts, on the global tracer provider, which the pipelines of
create_query_pipeline use. It serves one run at a time: a step that ends while a run is observed goes to that run's
stage stream; two overlapping runs may mix their steps (docs/UI_BRIEF.md, OQ-3); a step that ends while no run is
observed goes nowhere. Read by PipelineQueryExecution and server/main.py.
"""

import logging
import threading
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass

from anyio import from_thread
from anyio.lowlevel import EventLoopToken
from anyio.streams.memory import MemoryObjectSendStream
from opentelemetry import trace
from opentelemetry.sdk.trace import ReadableSpan, SpanProcessor, TracerProvider
from opentelemetry.trace import StatusCode

from rag_advanced.server.query.schemas import StageEvent

# yapypl's published span attributes (its README, "Tracing").
_HANDLER_ROLE_ATTRIBUTE = "yapypl.handler.role"
_HANDLER_NAME_ATTRIBUTE = "yapypl.handler.name"
_PROCESSOR_ROLE = "processor"
_NANOSECONDS_PER_MILLISECOND = 1_000_000

_logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class _ObservedRun:
    """Where the steps of the observed run go: its stage stream, and the event loop that receives them."""

    stage_sender: MemoryObjectSendStream[StageEvent]
    event_loop_token: EventLoopToken


class RunStepSpanProcessor(SpanProcessor):
    """Passes each processor call span that ends without an error to the observed run, as a stage event."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._observed_run: _ObservedRun | None = None

    @contextmanager
    def observing(
        self, stage_sender: MemoryObjectSendStream[StageEvent], event_loop_token: EventLoopToken
    ) -> Iterator[None]:
        """Observe one run until the block ends. A later observing() takes the steps over; when the block ends,
        the observation ends only if it is still this run's."""
        observed_run = _ObservedRun(stage_sender, event_loop_token)
        with self._lock:
            self._observed_run = observed_run
        try:
            yield
        finally:
            with self._lock:
                if self._observed_run is observed_run:
                    self._observed_run = None

    def on_end(self, span: ReadableSpan) -> None:
        """Hand the step of a processor call span to the observed run, in the event loop's thread. It runs in the
        handler's worker thread, before yapypl passes the handler's result on, and never raises: an exception here
        would fail the handler call."""
        stage_event = stage_event_of(span)
        if stage_event is None:
            return
        with self._lock:
            observed_run = self._observed_run
        if observed_run is None:
            return
        try:
            from_thread.run_sync(
                observed_run.stage_sender.send_nowait, stage_event, token=observed_run.event_loop_token
            )
        except Exception:
            _logger.warning("The step %s reached no run", stage_event.name, exc_info=True)


def stage_event_of(span: ReadableSpan) -> StageEvent | None:
    """The stage event of a processor call span that ended without an error; None for any other span."""
    attributes = span.attributes or {}
    if attributes.get(_HANDLER_ROLE_ATTRIBUTE) != _PROCESSOR_ROLE or span.status.status_code is StatusCode.ERROR:
        return None
    if span.start_time is None or span.end_time is None:
        return None
    duration_ms = round((span.end_time - span.start_time) / _NANOSECONDS_PER_MILLISECOND)
    return StageEvent(name=str(attributes[_HANDLER_NAME_ATTRIBUTE]), duration_ms=duration_ms)


# The one processor of the process: the global tracer provider is set once per process.
_installed_run_step_span_processor: RunStepSpanProcessor | None = None


def install_run_step_span_processor() -> RunStepSpanProcessor:
    """Return the one processor of the process, installing it on a new global TracerProvider the first time.

    Raise RuntimeError when another provider is already the global one: the server would then see no step.
    """
    global _installed_run_step_span_processor
    if _installed_run_step_span_processor is not None:
        return _installed_run_step_span_processor
    run_step_span_processor = RunStepSpanProcessor()
    tracer_provider = TracerProvider()
    tracer_provider.add_span_processor(run_step_span_processor)
    trace.set_tracer_provider(tracer_provider)
    if trace.get_tracer_provider() is not tracer_provider:
        raise RuntimeError("another tracer provider is already the global one, so the server would see no step")
    _installed_run_step_span_processor = run_step_span_processor
    return run_step_span_processor
