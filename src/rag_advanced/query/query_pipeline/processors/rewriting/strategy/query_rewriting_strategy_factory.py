"""QueryRewritingStrategyFactory, which creates the rewriting strategy of a run."""

from openai import OpenAI as OpenAIClient

from rag_advanced.query.query_pipeline.processors.rewriting.strategy.openai_query_rewriting_strategy import (
    OpenAIQueryRewritingStrategy,
)
from rag_advanced.query.query_pipeline.processors.rewriting.strategy.query_rewriting_strategy import (
    QueryRewritingStrategy,
)
from rag_advanced.settings import Settings


class QueryRewritingStrategyFactory:
    """Creates the one rewriting strategy there is, the OpenAI one."""

    @staticmethod
    def create(settings: Settings, openai_client: OpenAIClient) -> QueryRewritingStrategy:
        return OpenAIQueryRewritingStrategy(settings.query.rewriting, openai_client)
