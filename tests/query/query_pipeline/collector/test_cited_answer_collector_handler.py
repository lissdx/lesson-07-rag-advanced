"""Tests of CitedAnswerCollectorHandler."""

from pathlib import Path

from rag_advanced.query.query_pipeline.collector.cited_answer_collector_handler import CitedAnswerCollectorHandler
from rag_advanced.query.query_pipeline.shared.messages.cited_answer_message import CitedAnswerMessage, Citations
from rag_advanced.query.query_pipeline.shared.messages.reranked_chunks_message import RerankingReport
from rag_advanced.query.query_pipeline.shared.query_request import check_query_request, create_question_message
from rag_advanced.settings import load_settings

REPOSITORY_ROOT = Path(__file__).parents[4]


def cited_answer(answer: str) -> CitedAnswerMessage:
    settings = load_settings(REPOSITORY_ROOT)
    request = {"question": "How do promotions work?", "access_level": "employee"}
    metadata = create_question_message(check_query_request(request, settings.access), settings).metadata
    return CitedAnswerMessage(
        metadata=metadata,
        rewriting=None,
        search_queries=(),
        reranking=RerankingReport(candidate_count=0, kept=(), repairs=()),
        answer=answer,
        citations=Citations(sources=(), unknown=()),
    )


def test_cited_answer_collector_handler_returns_the_messages_in_their_order():
    first, second = cited_answer("first"), cited_answer("second")
    collector = CitedAnswerCollectorHandler()
    collector.handle(first)
    collector.handle(second)
    assert collector.finish() == (first, second)
    assert collector.name == "cited-answers"


def test_cited_answer_collector_handler_returns_nothing_for_no_message():
    assert CitedAnswerCollectorHandler().finish() == ()
