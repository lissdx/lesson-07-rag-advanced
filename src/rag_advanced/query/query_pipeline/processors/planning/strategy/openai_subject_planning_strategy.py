"""OpenAISubjectPlanningStrategy, the subject planning done by an OpenAI model with structured output."""

from typing import Literal

from openai import OpenAI as OpenAIClient
from pydantic import BaseModel, create_model

from rag_advanced.query.query_pipeline.processors.planning.strategy.subject_planning_strategy import (
    SubjectPlanningStrategy,
)
from rag_advanced.settings import QueryPlanning


class OpenAISubjectPlanningStrategy(SubjectPlanningStrategy):
    """Asks the planning model of [query.planning] for the subjects, the vocabulary given as the enum of the schema."""

    def __init__(
        self,
        query_planning_settings: QueryPlanning,
        subject_names: tuple[str, ...],
        openai_client: OpenAIClient,
    ) -> None:
        self._query_planning_settings = query_planning_settings
        self._subject_names = subject_names
        self._openai_client = openai_client
        # The answer's schema: a list of names of the vocabulary. The count and the
        # repeats are checked by SubjectPlanningProcessorHandler, for any strategy.
        self._planned_subjects: type[BaseModel] = create_model(
            "PlannedSubjects",
            subjects=(list[Literal[subject_names]], ...),
        )

    def plan(self, search_query: str, max_subjects: int) -> tuple[str, ...]:
        settings = self._query_planning_settings
        names = "\n".join(self._subject_names)
        response = self._openai_client.responses.parse(
            model=settings.model,
            reasoning={"effort": settings.reasoning_effort},
            instructions=settings.instructions,
            input=f"Subjects:\n{names}\n\nPick at most {max_subjects}.\n\nSearch query:\n{search_query}",
            text_format=self._planned_subjects,
        )
        if response.output_parsed is None:  # the model refused
            return ()
        return tuple(response.output_parsed.subjects)
