"""SubjectPlanningStrategyFactory, which creates the subject planning strategy of a run."""

from openai import OpenAI as OpenAIClient

from rag_advanced.query.query_pipeline.processors.planning.strategy.openai_subject_planning_strategy import (
    OpenAISubjectPlanningStrategy,
)
from rag_advanced.query.query_pipeline.processors.planning.strategy.subject_planning_strategy import (
    SubjectPlanningStrategy,
)
from rag_advanced.settings import Settings


class SubjectPlanningStrategyFactory:
    """Creates the one subject planning strategy there is, the OpenAI one."""

    @staticmethod
    def create(settings: Settings, openai_client: OpenAIClient) -> SubjectPlanningStrategy:
        return OpenAISubjectPlanningStrategy(settings.query.planning, settings.subjects.names, openai_client)
