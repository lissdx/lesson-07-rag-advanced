"""PipelineQueryExecution: one run of the query pipeline for a checked request, behind QueryExecution.

It builds the pipeline with the query application's functions, as the command query does, runs it in the server's
task group, and yields the start, a stage for each step as RunStepSpanProcessor reports it, and the cited answer.
It sends no note. A failed run raises the pipeline's error after the last step it reported. Read by server/main.py
and query/router.py.
"""

import math
from collections.abc import AsyncIterator, Sequence

from anyio import CancelScope, create_memory_object_stream
from anyio.abc import TaskGroup
from anyio.lowlevel import current_token
from anyio.streams.memory import MemoryObjectSendStream
from yapypl import Pipeline

from rag_advanced.query.main import create_query_pipeline
from rag_advanced.query.query_pipeline.collector.cited_answer_collector_handler import CitedAnswerCollectorHandler
from rag_advanced.query.query_pipeline.feeder.question_feeder_handler import QuestionFeederHandler
from rag_advanced.query.query_pipeline.shared.messages.cited_answer_message import CitedAnswerMessage
from rag_advanced.query.query_pipeline.shared.query_request import QueryRequest, create_question_message
from rag_advanced.server.query.query_execution import QueryExecution
from rag_advanced.server.query.query_resources import QueryResources
from rag_advanced.server.query.run_step_span_processor import RunStepSpanProcessor
from rag_advanced.server.query.schemas import AnswerEvent, QueryRunEvent, StageEvent, StartEvent
from rag_advanced.settings import Settings


class PipelineQueryExecution(QueryExecution):
    """Runs the query pipeline once for each checked request, with the resources the server opened at its start."""

    def __init__(
        self,
        settings: Settings,
        query_resources: QueryResources,
        run_step_span_processor: RunStepSpanProcessor,
        run_task_group: TaskGroup,
    ) -> None:
        self._settings = settings
        self._query_resources = query_resources
        self._run_step_span_processor = run_step_span_processor
        self._run_task_group = run_task_group

    async def run(self, query_request: QueryRequest) -> AsyncIterator[QueryRunEvent]:
        yield StartEvent(question=query_request.question, access_level=query_request.access_level)
        pipeline = create_query_pipeline(
            self._settings,
            QuestionFeederHandler((create_question_message(query_request, self._settings),)),
            CitedAnswerCollectorHandler(),
            self._query_resources.query_strategies,
            self._query_resources.checked_subject_collection,
        )
        stage_sender, stage_receiver = create_memory_object_stream[StageEvent](math.inf)
        run_outcome = _RunOutcome()
        run_scope = CancelScope()
        with self._run_step_span_processor.observing(stage_sender, current_token()):
            # The pipeline runs in the server's task group: this generator holds no task group or cancel scope
            # across a yield (PEP 789), and only cancels the run when its stream ends early.
            self._run_task_group.start_soon(_run_pipeline, pipeline, stage_sender, run_outcome, run_scope)
            try:
                async with stage_receiver:
                    async for stage_event in stage_receiver:
                        yield stage_event
            finally:
                run_scope.cancel()
        cited_answer = run_outcome.cited_answer()
        yield AnswerEvent(text=cited_answer.answer, sources=list(cited_answer.citations.sources))


class _RunOutcome:
    """What a run ended with: its cited answers, or its error."""

    def __init__(self) -> None:
        self.cited_answers: Sequence[CitedAnswerMessage] | None = None
        self.error: Exception | None = None

    def cited_answer(self) -> CitedAnswerMessage:
        """The run's one cited answer; raise the run's error, or RuntimeError when the run ended with neither."""
        if self.error is not None:
            raise self.error
        if not self.cited_answers:
            raise RuntimeError("the run ended without a cited answer")
        return self.cited_answers[0]


async def _run_pipeline(
    pipeline: Pipeline[tuple[CitedAnswerMessage, ...]],
    stage_sender: MemoryObjectSendStream[StageEvent],
    run_outcome: _RunOutcome,
    run_scope: CancelScope,
) -> None:
    """Run the pipeline in its cancel scope; keep its result or its error; close the stage stream at its end.

    No exception leaves it, so a failed run never cancels the server's task group. Each step reaches the stream
    before yapypl passes its result on, so every stage event is in the stream before it closes.
    """
    async with stage_sender:
        with run_scope:
            try:
                run_outcome.cited_answers = await pipeline.run()
            except Exception as error:
                run_outcome.error = error
