"""QueryEmbeddingProcessorHandler, which gives each search query its vector."""

from yapypl import ProcessorHandler

from rag_advanced.query.query_pipeline.processors.query_embedding.strategy.query_embedding_strategy import (
    QueryEmbeddingStrategy,
)
from rag_advanced.query.query_pipeline.shared.messages.embedded_question_message import (
    EmbeddedQuestionMessage,
    EmbeddedSearchQuery,
)
from rag_advanced.query.query_pipeline.shared.messages.planned_question_message import PlannedQuestionMessage


class QueryEmbeddingProcessorHandler(ProcessorHandler[PlannedQuestionMessage, EmbeddedQuestionMessage]):
    """Embeds the text of each search query with its strategy."""

    def __init__(self, query_embedding_strategy: QueryEmbeddingStrategy) -> None:
        super().__init__(name="query-embedding", description="gives each search query its vector")
        self._query_embedding_strategy = query_embedding_strategy

    def handle(self, message: PlannedQuestionMessage) -> EmbeddedQuestionMessage:
        search_queries = tuple(
            EmbeddedSearchQuery(search_query=search_query, vector=self._query_embedding_strategy.embed(search_query.text))
            for search_query in message.search_queries
        )
        return EmbeddedQuestionMessage(metadata=message.metadata, rewriting=message.rewriting, search_queries=search_queries)
