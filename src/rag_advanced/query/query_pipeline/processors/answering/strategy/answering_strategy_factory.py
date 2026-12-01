"""AnsweringStrategyFactory, which creates the answering strategy of a run."""

from openai import OpenAI as OpenAIClient

from rag_advanced.query.query_pipeline.processors.answering.strategy.answering_strategy import AnsweringStrategy
from rag_advanced.query.query_pipeline.processors.answering.strategy.openai_answering_strategy import (
    OpenAIAnsweringStrategy,
)
from rag_advanced.settings import Settings


class AnsweringStrategyFactory:
    """Creates the one answering strategy there is, the OpenAI one."""

    @staticmethod
    def create(settings: Settings, openai_client: OpenAIClient) -> AnsweringStrategy:
        return OpenAIAnsweringStrategy(settings.query.answering, openai_client)
