"""FaithfulnessJudgingStrategyFactory, which creates the faithfulness judging strategy of a run."""

from openai import OpenAI as OpenAIClient

from evals.judging.faithfulness.strategy.faithfulness_judging_strategy import FaithfulnessJudgingStrategy
from evals.judging.faithfulness.strategy.openai_faithfulness_judging_strategy import (
    OpenAIFaithfulnessJudgingStrategy,
)
from rag_advanced.settings import Settings


class FaithfulnessJudgingStrategyFactory:
    """Creates the one faithfulness judging strategy there is, the OpenAI one."""

    @staticmethod
    def create(settings: Settings, openai_client: OpenAIClient) -> FaithfulnessJudgingStrategy:
        return OpenAIFaithfulnessJudgingStrategy(settings.evals.faithfulness, openai_client)
