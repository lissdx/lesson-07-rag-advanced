"""QueryEmbeddingProcessorHandler, which gives each search query its vector, before the subject planning."""

from yapypl import ProcessorHandler

from rag_advanced.query.query_pipeline.processors.query_embedding.strategy.query_embedding_strategy import (
    QueryEmbeddingStrategy,
)
from rag_advanced.query.query_pipeline.shared.messages.embedded_question_message import (
    EmbeddedQuestionMessage,
    EmbeddedSearchQuery,
)
from rag_advanced.query.query_pipeline.shared.messages.question_message import QuestionMessage


class QueryEmbeddingProcessorHandler(ProcessorHandler[QuestionMessage, EmbeddedQuestionMessage]):
    """Embeds the text of each search query with its strategy; the planner and the retrieval use the vector."""

    def __init__(self, query_embedding_strategy: QueryEmbeddingStrategy) -> None:
        super().__init__(name="query-embedding", description="gives each search query its vector")
        self._query_embedding_strategy = query_embedding_strategy

    def handle(self, message: QuestionMessage) -> EmbeddedQuestionMessage:
        search_queries = tuple(
            EmbeddedSearchQuery(text=text, vector=self._query_embedding_strategy.embed(text))
            for text in message.search_queries
        )
        return EmbeddedQuestionMessage(metadata=message.metadata, rewriting=message.rewriting, search_queries=search_queries)
