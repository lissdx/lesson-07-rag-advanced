"""Tests of QueryEmbeddingProcessorHandler, with a stub in place of the query embedding strategy."""

from dataclasses import replace
from pathlib import Path

from rag_advanced.query.query_pipeline.processors.query_embedding.query_embedding_processor_handler import (
    QueryEmbeddingProcessorHandler,
)
from rag_advanced.query.query_pipeline.processors.query_embedding.strategy.query_embedding_strategy import (
    QueryEmbeddingStrategy,
)
from rag_advanced.query.query_pipeline.shared.messages.embedded_question_message import EmbeddedSearchQuery
from rag_advanced.query.query_pipeline.shared.messages.question_message import QuestionMessage, RewritingReport
from rag_advanced.query.query_pipeline.shared.query_request import check_query_request, create_question_message
from rag_advanced.settings import load_settings

REPOSITORY_ROOT = Path(__file__).parents[5]
SETTINGS = load_settings(REPOSITORY_ROOT)


class StubQueryEmbeddingStrategy(QueryEmbeddingStrategy):
    """Returns a vector of the text's length and records the texts."""

    def __init__(self) -> None:
        self.texts: list[str] = []

    def embed(self, text: str) -> tuple[float, ...]:
        self.texts.append(text)
        return (float(len(text)), 1.0)


def question_message(*search_queries: str) -> QuestionMessage:
    request = {"question": "Can I take a part-time job?", "access_level": "employee"}
    message = create_question_message(check_query_request(request, SETTINGS.access), SETTINGS)
    rewriting = RewritingReport(returned=search_queries, kept=search_queries, repairs=())
    return replace(message, search_queries=search_queries, rewriting=rewriting)


def test_query_embedding_processor_handler_embeds_each_search_query_in_order():
    strategy = StubQueryEmbeddingStrategy()
    handler = QueryEmbeddingProcessorHandler(strategy)
    original = question_message("side job policy", "laptop return")
    message = handler.handle(original)
    assert strategy.texts == ["side job policy", "laptop return"]
    assert message.search_queries == (
        EmbeddedSearchQuery(text="side job policy", vector=(15.0, 1.0)),
        EmbeddedSearchQuery(text="laptop return", vector=(13.0, 1.0)),
    )
    assert (message.metadata, message.rewriting) == (original.metadata, original.rewriting)
    assert handler.name == "query-embedding"


def test_query_embedding_processor_handler_embeds_the_original_question_without_rewriting():
    strategy = StubQueryEmbeddingStrategy()
    request = {"question": "Can I take a part-time job?", "access_level": "employee"}
    original = create_question_message(check_query_request(request, SETTINGS.access), SETTINGS)
    message = QueryEmbeddingProcessorHandler(strategy).handle(original)
    assert strategy.texts == ["Can I take a part-time job?"]
    assert message.search_queries == (EmbeddedSearchQuery(text="Can I take a part-time job?", vector=(27.0, 1.0)),)
    assert message.rewriting is None
