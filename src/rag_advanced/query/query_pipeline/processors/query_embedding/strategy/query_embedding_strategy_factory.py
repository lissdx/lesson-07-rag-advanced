"""QueryEmbeddingStrategyFactory, which creates the query embedding strategy of a run."""

from openai import OpenAI as OpenAIClient

from rag_advanced.query.query_pipeline.processors.query_embedding.strategy.openai_query_embedding_strategy import (
    OpenAIQueryEmbeddingStrategy,
)
from rag_advanced.query.query_pipeline.processors.query_embedding.strategy.query_embedding_strategy import (
    QueryEmbeddingStrategy,
)
from rag_advanced.settings import Settings


class QueryEmbeddingStrategyFactory:
    """Creates the one query embedding strategy there is, the OpenAI one."""

    @staticmethod
    def create(settings: Settings, openai_client: OpenAIClient) -> QueryEmbeddingStrategy:
        return OpenAIQueryEmbeddingStrategy(settings.embedding, openai_client)
