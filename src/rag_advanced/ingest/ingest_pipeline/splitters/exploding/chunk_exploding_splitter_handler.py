"""ChunkExplodingSplitterHandler, which sends one message per chunk of a document."""

from collections.abc import Sequence

from yapypl import SplitterHandler

from rag_advanced.ingest.ingest_pipeline.shared.messages.chunk_message import ChunkMessage
from rag_advanced.ingest.ingest_pipeline.shared.messages.chunked_document_message import ChunkedDocumentMessage


class ChunkExplodingSplitterHandler(SplitterHandler[ChunkedDocumentMessage, ChunkMessage]):
    """Turns the chunk texts of a document into chunk messages, each with the document's metadata and subjects."""

    def __init__(self) -> None:
        super().__init__(name="chunk-exploding", description="sends one message per chunk of a document")

    def handle(self, message: ChunkedDocumentMessage) -> Sequence[ChunkMessage]:
        return [ChunkMessage(metadata=message.metadata, subjects=message.subjects, text=text) for text in message.chunk_texts]
