"""TaggedDocumentMessage, a document with the subjects it was tagged with."""

from dataclasses import dataclass

from yapypl import Message

from rag_advanced.ingest.ingest_pipeline.shared.messages.document_metadata import DocumentMetadata


@dataclass(frozen=True)
class TaggedDocumentMessage(Message):
    """A document with its metadata, its text and its one to three subjects."""

    metadata: DocumentMetadata
    text: str
    subjects: tuple[str, ...]
