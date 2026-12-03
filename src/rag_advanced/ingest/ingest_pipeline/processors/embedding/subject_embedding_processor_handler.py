"""SubjectEmbeddingProcessorHandler, which gives each subject chunk the vector of its text."""

from yapypl import ProcessorHandler

from rag_advanced.ingest.ingest_pipeline.processors.embedding.strategy.embedding_strategy import EmbeddingStrategy
from rag_advanced.ingest.ingest_pipeline.shared.messages.embedded_subject_chunk_message import (
    EmbeddedSubjectChunkMessage,
)
from rag_advanced.ingest.ingest_pipeline.shared.messages.subject_chunk_message import SubjectChunkMessage


class SubjectEmbeddingProcessorHandler(ProcessorHandler[SubjectChunkMessage, EmbeddedSubjectChunkMessage]):
    """Embeds the subject text of a subject chunk with the embedding strategy of the run."""

    def __init__(self, embedding_strategy: EmbeddingStrategy) -> None:
        super().__init__(name="subject-embedding", description="gives each subject the vector of its text")
        self._embedding_strategy = embedding_strategy

    def handle(self, message: SubjectChunkMessage) -> EmbeddedSubjectChunkMessage:
        return EmbeddedSubjectChunkMessage(subject_chunk=message, vector=self._embedding_strategy.embed(message.text))
