"""TaggedDocumentMessage, a document whose chunks carry the subjects they were tagged with."""

from dataclasses import dataclass

from yapypl import Message

from rag_advanced.ingest.ingest_pipeline.shared.messages.document_metadata import DocumentMetadata
from rag_advanced.ingest.ingest_pipeline.shared.messages.tagged_chunk_text import TaggedChunkText


@dataclass(frozen=True)
class TaggedDocumentMessage(Message):
    """A document with its metadata and each of its chunks with its vector and its own subjects, in their order."""

    metadata: DocumentMetadata
    chunks: tuple[TaggedChunkText, ...]
