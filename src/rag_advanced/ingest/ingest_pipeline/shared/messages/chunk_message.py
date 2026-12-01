"""ChunkMessage, one chunk of a document."""

from dataclasses import dataclass

from yapypl import Message

from rag_advanced.ingest.ingest_pipeline.shared.messages.document_metadata import DocumentMetadata


@dataclass(frozen=True)
class ChunkMessage(Message):
    """A chunk's text with its document's metadata and subjects."""

    metadata: DocumentMetadata
    subjects: tuple[str, ...]
    text: str
