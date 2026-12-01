"""EmbeddingStrategyFactory, which creates the embedding strategy of a run."""

from openai import OpenAI as OpenAIClient

from rag_advanced.ingest.ingest_pipeline.processors.embedding.strategy.embedding_strategy import EmbeddingStrategy
from rag_advanced.ingest.ingest_pipeline.processors.embedding.strategy.openai_embedding_strategy import (
    OpenAIEmbeddingStrategy,
)
from rag_advanced.settings import Settings


class EmbeddingStrategyFactory:
    """Creates the one embedding strategy there is, the OpenAI one."""

    @staticmethod
    def create(settings: Settings, openai_client: OpenAIClient) -> EmbeddingStrategy:
        return OpenAIEmbeddingStrategy(settings.embedding, openai_client)
