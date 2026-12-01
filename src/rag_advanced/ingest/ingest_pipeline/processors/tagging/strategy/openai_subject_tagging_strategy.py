"""OpenAISubjectTaggingStrategy, the subject tagging done by an OpenAI model with structured output."""

from typing import Literal

from openai import OpenAI as OpenAIClient
from pydantic import BaseModel, create_model

from rag_advanced.ingest.ingest_pipeline.processors.tagging.strategy.subject_tagging_strategy import (
    SubjectTaggingStrategy,
)
from rag_advanced.settings import IngestTagging


class OpenAISubjectTaggingStrategy(SubjectTaggingStrategy):
    """Asks the tagging model of [ingest.tagging] for the subjects, the vocabulary given as the enum of the schema."""

    def __init__(
        self,
        ingest_tagging_settings: IngestTagging,
        subject_names: tuple[str, ...],
        openai_client: OpenAIClient,
    ) -> None:
        self._ingest_tagging_settings = ingest_tagging_settings
        self._subject_names = subject_names
        self._openai_client = openai_client
        # The answer's schema: a list of names of the vocabulary. The count and the
        # repeats are checked by SubjectTaggingProcessorHandler, for any strategy.
        self._document_subjects: type[BaseModel] = create_model(
            "DocumentSubjects",
            subjects=(list[Literal[subject_names]], ...),
        )

    def tag(self, document_text: str) -> tuple[str, ...]:
        settings = self._ingest_tagging_settings
        names = "\n".join(self._subject_names)
        response = self._openai_client.responses.parse(
            model=settings.model,
            reasoning={"effort": settings.reasoning_effort},
            instructions=settings.instructions,
            input=f"Subjects:\n{names}\n\nDocument:\n{document_text}",
            text_format=self._document_subjects,
        )
        if response.output_parsed is None:  # the model refused
            return ()
        return tuple(response.output_parsed.subjects)
