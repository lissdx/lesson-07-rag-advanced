"""Tests of QueryEmbeddingProcessorHandler, with a stub in place of the query embedding strategy."""

from pathlib import Path

from rag_advanced.query.query_pipeline.processors.query_embedding.query_embedding_processor_handler import (
    QueryEmbeddingProcessorHandler,
)
from rag_advanced.query.query_pipeline.processors.query_embedding.strategy.query_embedding_strategy import (
    QueryEmbeddingStrategy,
)
from rag_advanced.query.query_pipeline.shared.messages.planned_question_message import (
    PlannedQuestionMessage,
    PlannedSearchQuery,
)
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


def planned_message(*search_queries: PlannedSearchQuery) -> PlannedQuestionMessage:
    request = {"question": "Can I take a part-time job?", "access_level": "employee"}
    metadata = create_question_message(check_query_request(request, SETTINGS.access), SETTINGS).metadata
    return PlannedQuestionMessage(metadata=metadata, rewriting=None, search_queries=search_queries)


def test_query_embedding_processor_handler_embeds_each_search_query_in_order():
    side_job = PlannedSearchQuery("side job policy", ("company_culture_and_norms",), None)
    laptop = PlannedSearchQuery("laptop return", (), "the planner picked no subject")
    strategy = StubQueryEmbeddingStrategy()
    handler = QueryEmbeddingProcessorHandler(strategy)
    original = planned_message(side_job, laptop)
    message = handler.handle(original)
    assert strategy.texts == ["side job policy", "laptop return"]
    assert [item.search_query for item in message.search_queries] == [side_job, laptop]
    assert [item.vector for item in message.search_queries] == [(15.0, 1.0), (13.0, 1.0)]
    assert (message.metadata, message.rewriting) == (original.metadata, original.rewriting)
    assert handler.name == "query-embedding"
