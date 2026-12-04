"""TaggedDocumentMessage, a document with the subjects it was tagged with."""

from dataclasses import dataclass

from yapypl import Message

from rag_advanced.db.collection_definition import FoundSubject
from rag_advanced.ingest.ingest_pipeline.shared.messages.document_metadata import DocumentMetadata
from rag_advanced.ingest.ingest_pipeline.shared.messages.embedded_chunk_text import EmbeddedChunkText


@dataclass(frozen=True)
class TaggedDocumentMessage(Message):
    """A document with its embedded chunks and its subjects, the most similar first."""

    metadata: DocumentMetadata
    chunks: tuple[EmbeddedChunkText, ...]
    subjects: tuple[FoundSubject, ...]
