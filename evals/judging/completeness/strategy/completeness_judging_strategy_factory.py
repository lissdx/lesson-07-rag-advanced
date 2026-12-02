"""CompletenessJudgingStrategyFactory, which creates the completeness judging strategy of a run."""

from openai import OpenAI as OpenAIClient

from evals.judging.completeness.strategy.completeness_judging_strategy import CompletenessJudgingStrategy
from evals.judging.completeness.strategy.openai_completeness_judging_strategy import (
    OpenAICompletenessJudgingStrategy,
)
from rag_advanced.settings import Settings


class CompletenessJudgingStrategyFactory:
    """Creates the one completeness judging strategy there is, the OpenAI one."""

    @staticmethod
    def create(settings: Settings, openai_client: OpenAIClient) -> CompletenessJudgingStrategy:
        return OpenAICompletenessJudgingStrategy(settings.evals.completeness, openai_client)
