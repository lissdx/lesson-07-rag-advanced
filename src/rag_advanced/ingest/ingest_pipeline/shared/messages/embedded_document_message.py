"""EmbeddedDocumentMessage, a document whose chunks have their vectors."""

from dataclasses import dataclass

from yapypl import Message

from rag_advanced.ingest.ingest_pipeline.shared.messages.document_metadata import DocumentMetadata
from rag_advanced.ingest.ingest_pipeline.shared.messages.embedded_chunk_text import EmbeddedChunkText


@dataclass(frozen=True)
class EmbeddedDocumentMessage(Message):
    """A document with its metadata and each of its chunks with its vector, in their order."""

    metadata: DocumentMetadata
    chunks: tuple[EmbeddedChunkText, ...]
