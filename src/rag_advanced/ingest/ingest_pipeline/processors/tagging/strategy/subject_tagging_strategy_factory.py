"""SubjectTaggingStrategyFactory, which creates the subject tagging strategy of a run."""

from openai import OpenAI as OpenAIClient

from rag_advanced.ingest.ingest_pipeline.processors.tagging.strategy.openai_subject_tagging_strategy import (
    OpenAISubjectTaggingStrategy,
)
from rag_advanced.ingest.ingest_pipeline.processors.tagging.strategy.subject_tagging_strategy import (
    SubjectTaggingStrategy,
)
from rag_advanced.settings import Settings


class SubjectTaggingStrategyFactory:
    """Creates the one subject tagging strategy there is, the OpenAI one."""

    @staticmethod
    def create(settings: Settings, openai_client: OpenAIClient) -> SubjectTaggingStrategy:
        return OpenAISubjectTaggingStrategy(settings.ingest.tagging, settings.subjects.names, openai_client)
