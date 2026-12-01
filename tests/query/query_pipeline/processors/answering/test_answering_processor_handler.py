"""Tests of AnsweringProcessorHandler, with a stub in place of the answering strategy."""

from datetime import date
from pathlib import Path

from rag_advanced.db.collection_definition import Audience, FoundChunk
from rag_advanced.query.query_pipeline.processors.answering.answering_processor_handler import (
    AnsweringProcessorHandler,
)
from rag_advanced.query.query_pipeline.processors.answering.strategy.answering_strategy import AnsweringStrategy
from rag_advanced.query.query_pipeline.shared.messages.reranked_chunks_message import (
    RerankedChunksMessage,
    RerankingReport,
)
from rag_advanced.query.query_pipeline.shared.query_request import check_query_request, create_question_message
from rag_advanced.settings import load_settings

REPOSITORY_ROOT = Path(__file__).parents[5]
SETTINGS = load_settings(REPOSITORY_ROOT)
QUESTION = "How do promotions work?"


def found(chunk_id: str) -> FoundChunk:
    return FoundChunk(
        chunk_id=chunk_id,
        rank=1,
        text=f"text of {chunk_id}",
        source=f"handbook/{chunk_id}.md",
        corpus="handbook",
        audience=Audience.ALL,
        last_updated=date(2025, 4, 13),
        subjects=(),
    )


class StubAnsweringStrategy(AnsweringStrategy):
    """Returns a fixed answer and records each request as (question, kept chunk ids)."""

    def __init__(self) -> None:
        self.requests: list[tuple[str, tuple[str, ...]]] = []

    def answer(self, question, kept_chunks):
        self.requests.append((question, tuple(chunk.chunk_id for chunk in kept_chunks)))
        return "Promotions follow calibration [handbook/making-a-career.md]."


def reranked_message(*kept: FoundChunk) -> RerankedChunksMessage:
    request = {"question": QUESTION, "access_level": "employee"}
    metadata = create_question_message(check_query_request(request, SETTINGS.access), SETTINGS).metadata
    reranking = RerankingReport(candidate_count=len(kept), kept=kept, repairs=())
    return RerankedChunksMessage(metadata=metadata, rewriting=None, search_queries=(), reranking=reranking)


def test_answering_processor_handler_passes_the_original_question_and_the_kept_chunks_in_order():
    strategy = StubAnsweringStrategy()
    original = reranked_message(found("titles-for-QA"), found("making-a-career"))
    handler = AnsweringProcessorHandler(strategy)
    message = handler.handle(original)
    assert strategy.requests == [(QUESTION, ("titles-for-QA", "making-a-career"))]
    assert message.answer == "Promotions follow calibration [handbook/making-a-career.md]."
    assert (message.metadata, message.rewriting, message.search_queries, message.reranking) == (
        original.metadata,
        original.rewriting,
        original.search_queries,
        original.reranking,
    )
    assert handler.name == "answering"


def test_answering_processor_handler_answers_with_no_kept_chunk():
    strategy = StubAnsweringStrategy()
    AnsweringProcessorHandler(strategy).handle(reranked_message())
    assert strategy.requests == [(QUESTION, ())]
