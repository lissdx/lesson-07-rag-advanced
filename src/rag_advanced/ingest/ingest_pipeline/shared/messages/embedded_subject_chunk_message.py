"""EmbeddedSubjectChunkMessage, a subject chunk with the vector of its text."""

from dataclasses import dataclass

from yapypl import Message

from rag_advanced.ingest.ingest_pipeline.shared.messages.subject_chunk_message import SubjectChunkMessage


@dataclass(frozen=True)
class EmbeddedSubjectChunkMessage(Message):
    """A subject chunk with the vector of its text."""

    subject_chunk: SubjectChunkMessage
    vector: tuple[float, ...]
