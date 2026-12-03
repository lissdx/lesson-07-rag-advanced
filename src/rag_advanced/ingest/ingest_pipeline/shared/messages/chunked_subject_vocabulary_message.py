"""ChunkedSubjectVocabularyMessage, the subject chunk of every subject of the subject file."""

from dataclasses import dataclass

from yapypl import Message

from rag_advanced.ingest.ingest_pipeline.shared.messages.subject_chunk_message import SubjectChunkMessage


@dataclass(frozen=True)
class ChunkedSubjectVocabularyMessage(Message):
    """The subject chunk of every subject, in the order of the file."""

    subject_chunks: tuple[SubjectChunkMessage, ...]
