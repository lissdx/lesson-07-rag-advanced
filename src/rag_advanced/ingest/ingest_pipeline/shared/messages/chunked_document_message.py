"""ChunkedDocumentMessage, a document cut into its chunks."""

from dataclasses import dataclass

from yapypl import Message

from rag_advanced.ingest.ingest_pipeline.shared.messages.document_metadata import DocumentMetadata


@dataclass(frozen=True)
class ChunkedDocumentMessage(Message):
    """A document with its metadata, its subjects and the texts of its chunks, in their order."""

    metadata: DocumentMetadata
    subjects: tuple[str, ...]
    chunk_texts: tuple[str, ...]
