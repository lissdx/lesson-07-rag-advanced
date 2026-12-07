"""Tests of PipelineQueryExecution: one run of the query pipeline, its steps from the trace, and its answer."""

import anyio
from yapypl import PipelineRunError

from rag_advanced.db.collection_definition import Audience
from rag_advanced.query.query_pipeline.shared.query_request import check_query_request
from rag_advanced.server.query.pipeline_query_execution import PipelineQueryExecution
from rag_advanced.server.query.query_resources import QueryResources
from rag_advanced.server.query.run_step_span_processor import install_run_step_span_processor
from rag_advanced.server.query.schemas import AnswerEvent, QueryRunEvent, StageEvent, StartEvent
from rag_advanced.settings import Settings, apply_parameters, load_settings

QUESTION = "How do promotions work?"
# The steps of the default pipeline of settings.toml, in its order; written here only, to pin them.
DEFAULT_STEPS = ["query-embedding", "subject-planning", "retrieval", "reranking", "answering", "citation"]


def run_requests(
    settings: Settings, query_resources: QueryResources, requests: list[tuple[str, str]]
) -> list[tuple[list[QueryRunEvent], PipelineRunError | None]]:
    """Run each (question, access level) in a row through one execution; return each run's events and its error."""

    async def run() -> list[tuple[list[QueryRunEvent], PipelineRunError | None]]:
        results = []
        async with anyio.create_task_group() as run_task_group:
            execution = PipelineQueryExecution(
                settings, query_resources, install_run_step_span_processor(), run_task_group
            )
            for question, access_level in requests:
                query_request = check_query_request(
                    {"question": question, "access_level": access_level}, settings.access
                )
                events: list[QueryRunEvent] = []
                error = None
                try:
                    async for event in execution.run(query_request):
                        events.append(event)
                except PipelineRunError as run_error:
                    error = run_error
                results.append((events, error))
        return results

    return anyio.run(run)


def stage_names(events: list[QueryRunEvent]) -> list[str]:
    return [event.name for event in events if isinstance(event, StageEvent)]


def test_pipeline_query_execution_yields_the_start_the_steps_and_the_answer(stub_query_resources, stub_answer):
    [(events, error)] = run_requests(load_settings(), stub_query_resources, [(QUESTION, "employee")])

    assert error is None
    assert events[0] == StartEvent(question=QUESTION, access_level="employee")
    assert [event.type for event in events] == ["start", *(["stage"] * len(DEFAULT_STEPS)), "answer"]
    assert stage_names(events) == DEFAULT_STEPS
    assert all(event.duration_ms >= 0 for event in events if isinstance(event, StageEvent))
    assert events[-1] == AnswerEvent(
        text=stub_answer, sources=["handbook/severance.md", "handbook/making-a-career.md"]
    )


def test_pipeline_query_execution_shows_the_rewriting_step_when_rewriting_is_on(stub_query_resources):
    settings = apply_parameters(load_settings(), "query", {"rewriting": True})

    [(events, error)] = run_requests(settings, stub_query_resources, [(QUESTION, "employee")])

    assert error is None
    assert stage_names(events) == ["query-rewriting", *DEFAULT_STEPS]


def test_pipeline_query_execution_reads_only_the_groups_of_the_access_level(stub_query_resources):
    retrieval = stub_query_resources.query_strategies.retrieval

    run_requests(load_settings(), stub_query_resources, [(QUESTION, "employee")])
    employee_groups = {chunk_filter.groups for chunk_filter in retrieval.chunk_filters}
    retrieval.chunk_filters.clear()
    run_requests(load_settings(), stub_query_resources, [(QUESTION, "manager")])
    manager_groups = {chunk_filter.groups for chunk_filter in retrieval.chunk_filters}

    assert employee_groups == {(Audience.ALL,)}
    assert manager_groups == {(Audience.ALL, Audience.MANAGER)}


def test_pipeline_query_execution_measures_the_duration_of_a_slow_step(
    stub_query_resources, replace_strategy, sleeping_answering_strategy
):
    query_resources = replace_strategy(stub_query_resources, answering=sleeping_answering_strategy)

    [(events, error)] = run_requests(load_settings(), query_resources, [(QUESTION, "employee")])

    durations = {event.name: event.duration_ms for event in events if isinstance(event, StageEvent)}
    assert error is None
    assert durations["answering"] >= sleeping_answering_strategy.seconds * 1000


def test_pipeline_query_execution_raises_the_error_of_a_failed_step_after_its_steps(
    stub_query_resources, replace_strategy, failing_reranking_strategy
):
    query_resources = replace_strategy(stub_query_resources, reranking=failing_reranking_strategy)

    [(events, error)] = run_requests(load_settings(), query_resources, [(QUESTION, "employee")])

    assert isinstance(error, PipelineRunError)
    assert events[0] == StartEvent(question=QUESTION, access_level="employee")
    assert stage_names(events) == ["query-embedding", "subject-planning", "retrieval"]
    assert not any(isinstance(event, AnswerEvent) for event in events)


def test_pipeline_query_execution_keeps_the_steps_of_runs_in_a_row_apart(stub_query_resources):
    results = run_requests(
        load_settings(), stub_query_resources, [("First?", "employee"), ("Second?", "manager"), ("Third?", "employee")]
    )

    for (events, error), (question, access_level) in zip(
        results, [("First?", "employee"), ("Second?", "manager"), ("Third?", "employee")], strict=True
    ):
        assert error is None
        assert events[0] == StartEvent(question=question, access_level=access_level)
        assert stage_names(events) == DEFAULT_STEPS
        assert isinstance(events[-1], AnswerEvent)
