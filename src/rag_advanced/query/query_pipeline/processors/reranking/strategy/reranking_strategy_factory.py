"""RerankingStrategyFactory, which creates the reranking strategy of a run."""

from openai import OpenAI as OpenAIClient

from rag_advanced.query.query_pipeline.processors.reranking.strategy.listwise_reranking_strategy import (
    ListwiseRerankingStrategy,
)
from rag_advanced.query.query_pipeline.processors.reranking.strategy.reranking_strategy import RerankingStrategy
from rag_advanced.settings import Settings


class RerankingStrategyFactory:
    """Creates the one reranking strategy there is, the listwise one."""

    @staticmethod
    def create(settings: Settings, openai_client: OpenAIClient) -> RerankingStrategy:
        return ListwiseRerankingStrategy(settings.query.reranking, openai_client)
