"""SubjectChunkingProcessorHandler, which turns each subject into its subject chunk."""

from yapypl import ProcessorHandler

from rag_advanced.ingest.ingest_pipeline.shared.messages.chunked_subject_vocabulary_message import (
    ChunkedSubjectVocabularyMessage,
)
from rag_advanced.ingest.ingest_pipeline.shared.messages.subject_chunk_message import SubjectChunkMessage
from rag_advanced.ingest.ingest_pipeline.shared.messages.subject_vocabulary_message import SubjectVocabularyMessage


class SubjectChunkingProcessorHandler(ProcessorHandler[SubjectVocabularyMessage, ChunkedSubjectVocabularyMessage]):
    """Turns each subject into its subject chunk: its name, its description and the text its vector is made of.
    Calls no model."""

    def __init__(self) -> None:
        super().__init__(name="subject-chunking", description="gives each subject the text its vector is made of")

    def handle(self, message: SubjectVocabularyMessage) -> ChunkedSubjectVocabularyMessage:
        subject_chunks = tuple(
            SubjectChunkMessage(
                name=entry.name, description=entry.description, text=_subject_text(entry.name, entry.description)
            )
            for entry in message.subjects
        )
        return ChunkedSubjectVocabularyMessage(subject_chunks=subject_chunks)


def _subject_text(name: str, description: str) -> str:
    """The text whose embedding is a subject's vector, as evals/experiments/scripts/create_subject_collection.py
    made it (line 58), so that the vectors match the ones measured."""
    return f"{name.replace('_', ' ')}: {description}"
