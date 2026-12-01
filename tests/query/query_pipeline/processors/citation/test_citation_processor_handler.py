"""Tests of CitationProcessorHandler."""

from datetime import date
from pathlib import Path

import pytest

from rag_advanced.db.collection_definition import Audience, FoundChunk
from rag_advanced.query.query_pipeline.processors.citation.citation_processor_handler import CitationProcessorHandler
from rag_advanced.query.query_pipeline.shared.messages.answer_message import AnswerMessage
from rag_advanced.query.query_pipeline.shared.messages.cited_answer_message import Citations
from rag_advanced.query.query_pipeline.shared.messages.reranked_chunks_message import RerankingReport
from rag_advanced.query.query_pipeline.shared.query_request import check_query_request, create_question_message
from rag_advanced.settings import load_settings

REPOSITORY_ROOT = Path(__file__).parents[5]
SETTINGS = load_settings(REPOSITORY_ROOT)
CAREER = "handbook/making-a-career.md"
QA = "handbook/titles-for-QA.md"


def found(source: str) -> FoundChunk:
    return FoundChunk(
        chunk_id=source,
        rank=1,
        text="text",
        source=source,
        corpus="handbook",
        audience=Audience.ALL,
        last_updated=date(2025, 4, 13),
        subjects=(),
    )


def answer_message(answer: str) -> AnswerMessage:
    request = {"question": "How do promotions work?", "access_level": "employee"}
    metadata = create_question_message(check_query_request(request, SETTINGS.access), SETTINGS).metadata
    reranking = RerankingReport(candidate_count=2, kept=(found(CAREER), found(QA)), repairs=())
    return AnswerMessage(metadata=metadata, rewriting=None, search_queries=(), reranking=reranking, answer=answer)


@pytest.mark.parametrize(
    ("answer", "citations"),
    [
        (f"Cycles run twice a year [{CAREER}]. O3 to O4 needs evidence [{QA}].", Citations((CAREER, QA), ())),
        (f"Twice a year [{CAREER}] [handbook/severance.md].", Citations((CAREER,), ("handbook/severance.md",))),
        (f"Evidence [{QA}, {CAREER}]; calibration [{CAREER}; 1].", Citations((QA, CAREER), ("1",))),
        (f"First [{QA}], again [{QA}], then [x], again [x].", Citations((QA,), ("x",))),
        ("The documents do not answer the question.", Citations((), ())),
    ],
    ids=["sources", "an-unknown-citation", "two-names-in-one-pair", "each-once-in-order", "no-citation"],
)
def test_citation_processor_handler_sorts_the_cited_names(answer, citations):
    message = CitationProcessorHandler().handle(answer_message(answer))
    assert message.citations == citations
    assert message.answer == answer


def test_citation_processor_handler_keeps_the_fields_of_the_answer_message():
    original = answer_message(f"Twice a year [{CAREER}].")
    handler = CitationProcessorHandler()
    message = handler.handle(original)
    assert (message.metadata, message.rewriting, message.search_queries, message.reranking) == (
        original.metadata,
        original.rewriting,
        original.search_queries,
        original.reranking,
    )
    assert handler.name == "citation"
