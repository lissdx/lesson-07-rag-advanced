"""Tests of RerankingProcessorHandler, with a stub in place of the reranking strategy."""

from datetime import date
from pathlib import Path

import pytest

from rag_advanced.db.collection_definition import Audience, FoundChunk
from rag_advanced.query.query_pipeline.processors.reranking.reranking_processor_handler import (
    RerankingProcessorHandler,
)
from rag_advanced.query.query_pipeline.processors.reranking.strategy.reranking_strategy import RerankingStrategy
from rag_advanced.query.query_pipeline.shared.messages.planned_question_message import PlannedSearchQuery
from rag_advanced.query.query_pipeline.shared.messages.retrieved_chunks_message import (
    RetrievedChunksMessage,
    RetrievedSearchQuery,
)
from rag_advanced.query.query_pipeline.shared.query_request import check_query_request, create_question_message
from rag_advanced.settings import QueryDefaults, load_settings

REPOSITORY_ROOT = Path(__file__).parents[5]
SETTINGS = load_settings(REPOSITORY_ROOT)
QUESTION = "Can I take a part-time job at another software company, and how long do I have to return my laptop?"


def found(chunk_id: str, rank: int) -> FoundChunk:
    return FoundChunk(
        chunk_id=chunk_id,
        rank=rank,
        text=f"text of {chunk_id}",
        source=f"handbook/{chunk_id}.md",
        corpus="handbook",
        audience=Audience.ALL,
        last_updated=date(2025, 4, 13),
        subjects=(),
    )


def ranked(*chunk_ids: str) -> tuple[FoundChunk, ...]:
    return tuple(found(chunk_id, rank) for rank, chunk_id in enumerate(chunk_ids, start=1))


class StubRerankingStrategy(RerankingStrategy):
    """Returns the given ids and records each request as (question, candidate ids, top_k)."""

    def __init__(self, answer: tuple[str, ...]) -> None:
        self.answer = answer
        self.requests: list[tuple[str, tuple[str, ...], int]] = []

    def rerank(self, question, candidates, top_k):
        self.requests.append((question, tuple(chunk.chunk_id for chunk in candidates), top_k))
        return self.answer


def retrieved_message(*candidate_lists: tuple[FoundChunk, ...]) -> RetrievedChunksMessage:
    request = {"question": QUESTION, "access_level": "employee"}
    metadata = create_question_message(check_query_request(request, SETTINGS.access), SETTINGS).metadata
    search_queries = tuple(
        RetrievedSearchQuery(
            search_query=PlannedSearchQuery(text=f"search query {number}", subjects=(), no_subjects_reason="none"),
            candidates=candidates,
            subject_filter_retry=None,
        )
        for number, candidates in enumerate(candidate_lists, start=1)
    )
    return RetrievedChunksMessage(metadata=metadata, rewriting=None, search_queries=search_queries)


def query_defaults(top_k: int) -> QueryDefaults:
    return QueryDefaults(
        search="vector",
        rewriting=False,
        rewriting_max_queries=5,
        planner_max_subjects="all",
        planner_sector=0.04,
        planner_min_subjects=2,
        retrieve_n=10,
        top_k=top_k,
    )


def rerank(answer, *candidate_lists, top_k=3):
    strategy = StubRerankingStrategy(answer)
    message = RerankingProcessorHandler(query_defaults(top_k), strategy).handle(retrieved_message(*candidate_lists))
    return message.reranking, strategy


def kept_ids(reranking) -> list[str]:
    return [chunk.chunk_id for chunk in reranking.kept]


def test_reranking_processor_handler_gives_the_candidates_of_all_search_queries_once_in_retrieval_order():
    _, strategy = rerank(("a",), ranked("a", "b", "c"), ranked("d", "b", "e"))
    assert strategy.requests == [(QUESTION, ("a", "b", "c", "d", "e"), 3)]


def test_reranking_processor_handler_keeps_the_top_k_in_the_model_order():
    reranking, _ = rerank(("c", "a", "b"), ranked("a", "b", "c", "d"))
    assert kept_ids(reranking) == ["c", "a", "b"]
    assert reranking.candidate_count == 4
    assert reranking.repairs == ()


def test_reranking_processor_handler_keeps_fewer_when_the_model_names_fewer():
    reranking, _ = rerank(("b",), ranked("a", "b", "c", "d"))
    assert kept_ids(reranking) == ["b"]
    assert reranking.repairs == ()


def test_reranking_processor_handler_keeps_every_candidate_when_there_are_fewer_than_top_k():
    reranking, _ = rerank(("b", "a"), ranked("a", "b"), top_k=3)
    assert kept_ids(reranking) == ["b", "a"]


@pytest.mark.parametrize(
    ("answer", "kept", "repairs"),
    [
        (("x", "b"), ["b"], ("reranking: dropped 1 id that is not a candidate",)),
        (("x", "y", "b"), ["b"], ("reranking: dropped 2 ids that are not candidates",)),
        (("b", "a", "b"), ["b", "a"], ("reranking: dropped 1 repeated id",)),
        (("d", "c", "b", "a"), ["d", "c", "b"], ("reranking: kept the first 3 of 4 ids",)),
        (
            ("b", "b", "x", "d", "c", "a"),
            ["b", "d", "c"],
            (
                "reranking: dropped 1 id that is not a candidate",
                "reranking: dropped 1 repeated id",
                "reranking: kept the first 3 of 4 ids",
            ),
        ),
    ],
    ids=["an-unknown-id", "two-unknown-ids", "a-repeated-id", "too-many-ids", "every-repair"],
)
def test_reranking_processor_handler_repairs_an_answer_that_breaks_the_form(answer, kept, repairs):
    reranking, _ = rerank(answer, ranked("a", "b", "c", "d"))
    assert kept_ids(reranking) == kept
    assert reranking.repairs == repairs


@pytest.mark.parametrize("answer", [(), ("x", "y")], ids=["a-refusal", "nothing-valid"])
def test_reranking_processor_handler_falls_back_to_the_retrieval_order(answer):
    reranking, _ = rerank(answer, ranked("a", "b"), ranked("c", "d"))
    assert kept_ids(reranking) == ["a", "b", "c"]
    assert reranking.repairs[-1] == (
        "reranking: the model named no candidate; kept the first 3 candidates in retrieval order"
    )


def test_reranking_processor_handler_makes_no_call_and_keeps_nothing_without_a_candidate():
    reranking, strategy = rerank(("a",), (), ())
    assert strategy.requests == []
    assert (reranking.candidate_count, reranking.kept, reranking.repairs) == (0, (), ())


def test_reranking_processor_handler_keeps_the_metadata_and_the_search_queries():
    original = retrieved_message(ranked("a", "b"))
    handler = RerankingProcessorHandler(query_defaults(3), StubRerankingStrategy(("a",)))
    message = handler.handle(original)
    assert (message.metadata, message.rewriting, message.search_queries) == (
        original.metadata,
        original.rewriting,
        original.search_queries,
    )
    assert handler.name == "reranking"
