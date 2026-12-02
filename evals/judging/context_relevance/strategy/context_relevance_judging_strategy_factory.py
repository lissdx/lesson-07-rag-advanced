"""ContextRelevanceJudgingStrategyFactory, which creates the context relevance judging strategy of a run."""

from openai import OpenAI as OpenAIClient

from evals.judging.context_relevance.strategy.context_relevance_judging_strategy import (
    ContextRelevanceJudgingStrategy,
)
from evals.judging.context_relevance.strategy.openai_context_relevance_judging_strategy import (
    OpenAIContextRelevanceJudgingStrategy,
)
from rag_advanced.settings import Settings


class ContextRelevanceJudgingStrategyFactory:
    """Creates the one context relevance judging strategy there is, the OpenAI one."""

    @staticmethod
    def create(settings: Settings, openai_client: OpenAIClient) -> ContextRelevanceJudgingStrategy:
        return OpenAIContextRelevanceJudgingStrategy(settings.evals.context_relevance, openai_client)
