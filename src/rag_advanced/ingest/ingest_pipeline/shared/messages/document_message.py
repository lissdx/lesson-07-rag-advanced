"""DocumentMessage, one document of a corpus as the feeder reads it."""

from dataclasses import dataclass

from yapypl import Message

from rag_advanced.ingest.ingest_pipeline.shared.messages.document_metadata import DocumentMetadata


@dataclass(frozen=True)
class DocumentMessage(Message):
    """A document with its metadata and its text, the frontmatter stripped."""

    metadata: DocumentMetadata
    text: str
