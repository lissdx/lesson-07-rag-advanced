"""RefusalCheckingStrategyFactory, which creates the refusal checking strategy of a run."""

from openai import OpenAI as OpenAIClient

from evals.judging.refusal.strategy.openai_refusal_checking_strategy import OpenAIRefusalCheckingStrategy
from evals.judging.refusal.strategy.refusal_checking_strategy import RefusalCheckingStrategy
from rag_advanced.settings import Settings


class RefusalCheckingStrategyFactory:
    """Creates the one refusal checking strategy there is, the OpenAI one."""

    @staticmethod
    def create(settings: Settings, openai_client: OpenAIClient) -> RefusalCheckingStrategy:
        return OpenAIRefusalCheckingStrategy(settings.evals.refusal, openai_client)
