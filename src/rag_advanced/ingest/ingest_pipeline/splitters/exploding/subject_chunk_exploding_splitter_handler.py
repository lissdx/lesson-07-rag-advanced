"""SubjectChunkExplodingSplitterHandler, which sends one message per subject chunk."""

from collections.abc import Sequence

from yapypl import SplitterHandler

from rag_advanced.ingest.ingest_pipeline.shared.messages.chunked_subject_vocabulary_message import (
    ChunkedSubjectVocabularyMessage,
)
from rag_advanced.ingest.ingest_pipeline.shared.messages.subject_chunk_message import SubjectChunkMessage


class SubjectChunkExplodingSplitterHandler(SplitterHandler[ChunkedSubjectVocabularyMessage, SubjectChunkMessage]):
    """Sends the subject chunks of the vocabulary one by one, in the order of the file."""

    def __init__(self) -> None:
        super().__init__(name="subject-chunk-exploding", description="sends one message per subject chunk")

    def handle(self, message: ChunkedSubjectVocabularyMessage) -> Sequence[SubjectChunkMessage]:
        return list(message.subject_chunks)
