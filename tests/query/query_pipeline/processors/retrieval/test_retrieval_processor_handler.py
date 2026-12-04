"""Tests of RetrievalProcessorHandler, with a stub in place of the retrieval strategy."""

from datetime import date
from pathlib import Path

from rag_advanced.db.chunk_database import ChunkFilter, RecencyRange
from rag_advanced.db.collection_definition import Audience, FoundChunk, FoundSubject
from rag_advanced.query.query_pipeline.processors.retrieval.retrieval_processor_handler import (
    RetrievalProcessorHandler,
)
from rag_advanced.query.query_pipeline.processors.retrieval.strategy.retrieval_strategy import RetrievalStrategy
from rag_advanced.query.query_pipeline.shared.messages.planned_question_message import (
    PlannedEmbeddedSearchQuery,
    PlannedQuestionMessage,
    PlannedSearchQuery,
)
from rag_advanced.query.query_pipeline.shared.messages.retrieved_chunks_message import SubjectFilterRetry
from rag_advanced.query.query_pipeline.shared.query_request import check_query_request, create_question_message
from rag_advanced.settings import QueryDefaults, load_settings

REPOSITORY_ROOT = Path(__file__).parents[5]
SETTINGS = load_settings(REPOSITORY_ROOT)
QUERY_DEFAULTS = QueryDefaults(
    search="vector",
    rewriting=False,
    rewriting_max_queries=5,
    planner_max_subjects="all",
    planner_sector=0.04,
    planner_min_subjects=2,
    retrieve_n=7,
    top_k=3,
)
PROMOTION_SUBJECTS = ("careers_titles_and_promotions",)
PLANNED_PROMOTION_SUBJECTS = (FoundSubject("careers_titles_and_promotions", 0.47),)


def found(chunk_id: str, rank: int = 1) -> FoundChunk:
    return FoundChunk(
        chunk_id=chunk_id,
        rank=rank,
        text=f"text of {chunk_id}",
        source=f"handbook/{chunk_id}.md",
        corpus="handbook",
        audience=Audience.ALL,
        last_updated=date(2025, 4, 13),
        subjects=PROMOTION_SUBJECTS,
    )


class StubRetrievalStrategy(RetrievalStrategy):
    """Returns the given results one call after another and records each call in `log`."""

    def __init__(self, *results: list[FoundChunk]) -> None:
        self.results = list(results)
        self.log: list[tuple[str, tuple[float, ...], ChunkFilter, int]] = []

    def retrieve(self, text, vector, chunk_filter, limit):
        self.log.append((text, tuple(vector), chunk_filter, limit))
        return self.results.pop(0)


def planned_message(*search_queries: PlannedSearchQuery, access_level="employee", updated=None):
    """The request with each search query planned, the n-th with the query vector (1.0, n)."""
    request = {"question": "How do promotions work?", "access_level": access_level}
    if updated is not None:
        request["updated"] = updated
    metadata = create_question_message(check_query_request(request, SETTINGS.access), SETTINGS).metadata
    planned_search_queries = tuple(
        PlannedEmbeddedSearchQuery(search_query=item, vector=(1.0, float(index)))
        for index, item in enumerate(search_queries)
    )
    return PlannedQuestionMessage(metadata=metadata, rewriting=None, search_queries=planned_search_queries)


def retrieve(strategy, message):
    return RetrievalProcessorHandler(QUERY_DEFAULTS, strategy).handle(message)


def planned(text: str, subjects=PLANNED_PROMOTION_SUBJECTS) -> PlannedSearchQuery:
    return PlannedSearchQuery(
        text=text, subjects=subjects, no_subjects_reason=None if subjects else "the subject collection returned no subject"
    )


def test_retrieval_processor_handler_passes_the_groups_of_an_employee_the_subjects_and_the_range():
    strategy = StubRetrievalStrategy([found("making-a-career")])
    message = planned_message(planned("promotions"), updated={"from": "2025-01-01"})
    retrieve(strategy, message)
    assert strategy.log == [
        (
            "promotions",
            (1.0, 0.0),
            ChunkFilter(
                groups=(Audience.ALL,),
                subjects=PROMOTION_SUBJECTS,
                recency_range=RecencyRange(date(2025, 1, 1), None),
            ),
            7,
        )
    ]


def test_retrieval_processor_handler_passes_the_groups_of_a_manager():
    strategy = StubRetrievalStrategy([found("promotion")])
    retrieve(strategy, planned_message(planned("promotions"), access_level="manager"))
    assert strategy.log[0][2].groups == (Audience.ALL, Audience.MANAGER)


def test_retrieval_processor_handler_retrieves_each_search_query_with_the_same_access_and_range():
    strategy = StubRetrievalStrategy([found("moonlighting")], [found("managing-work-devices")])
    message = planned_message(
        planned("side job policy"), planned("laptop return", subjects=()), updated={"to": "2026-06-30"}
    )
    result = retrieve(strategy, message)
    filters = [entry[2] for entry in strategy.log]
    assert [entry[0] for entry in strategy.log] == ["side job policy", "laptop return"]
    assert [entry[1] for entry in strategy.log] == [(1.0, 0.0), (1.0, 1.0)]
    assert {chunk_filter.groups for chunk_filter in filters} == {(Audience.ALL,)}
    assert {chunk_filter.recency_range for chunk_filter in filters} == {RecencyRange(None, date(2026, 6, 30))}
    assert [chunk_filter.subjects for chunk_filter in filters] == [PROMOTION_SUBJECTS, ()]
    assert [item.candidates for item in result.search_queries] == [
        (found("moonlighting"),),
        (found("managing-work-devices"),),
    ]


def test_retrieval_processor_handler_searches_again_without_the_subject_filter_when_it_finds_nothing():
    strategy = StubRetrievalStrategy([], [found("making-a-career", 1), found("titles-for-QA", 2)])
    message = planned_message(planned("promotions"), updated={"from": "2025-01-01"})
    result = retrieve(strategy, message)
    first_filter, second_filter = (entry[2] for entry in strategy.log)
    assert second_filter.subjects == ()
    assert (second_filter.groups, second_filter.recency_range) == (first_filter.groups, first_filter.recency_range)
    [retrieved] = result.search_queries
    assert retrieved.subject_filter_retry == SubjectFilterRetry(subjects=PROMOTION_SUBJECTS, candidate_count=2)
    assert retrieved.candidates == (found("making-a-career", 1), found("titles-for-QA", 2))
    assert retrieved.search_query == planned("promotions")


def test_retrieval_processor_handler_does_not_search_again_without_subjects():
    strategy = StubRetrievalStrategy([])
    result = retrieve(strategy, planned_message(planned("promotions", subjects=()), updated={"from": "2030-01-01"}))
    assert len(strategy.log) == 1
    [retrieved] = result.search_queries
    assert (retrieved.candidates, retrieved.subject_filter_retry) == ((), None)


def test_retrieval_processor_handler_does_not_search_again_after_a_result():
    strategy = StubRetrievalStrategy([found("making-a-career")])
    result = retrieve(strategy, planned_message(planned("promotions")))
    assert len(strategy.log) == 1
    assert result.search_queries[0].subject_filter_retry is None


def test_retrieval_processor_handler_keeps_the_metadata_and_the_rewriting():
    original = planned_message(planned("promotions"))
    strategy = StubRetrievalStrategy([found("making-a-career")])
    handler = RetrievalProcessorHandler(QUERY_DEFAULTS, strategy)
    result = handler.handle(original)
    assert (result.metadata, result.rewriting) == (original.metadata, original.rewriting)
    assert handler.name == "retrieval"
