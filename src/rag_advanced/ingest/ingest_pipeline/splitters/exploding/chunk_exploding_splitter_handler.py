"""ChunkExplodingSplitterHandler, which sends one message per chunk of a tagged document."""

from collections.abc import Sequence

from yapypl import SplitterHandler

from rag_advanced.ingest.ingest_pipeline.shared.messages.chunk_message import ChunkMessage
from rag_advanced.ingest.ingest_pipeline.shared.messages.embedded_chunk_message import EmbeddedChunkMessage
from rag_advanced.ingest.ingest_pipeline.shared.messages.tagged_document_message import TaggedDocumentMessage


class ChunkExplodingSplitterHandler(SplitterHandler[TaggedDocumentMessage, EmbeddedChunkMessage]):
    """Turns the tagged chunks of a document into chunk messages, each with its vector, its document's metadata and
    its own subjects."""

    def __init__(self) -> None:
        super().__init__(name="chunk-exploding", description="sends one message per chunk of a document")

    def handle(self, message: TaggedDocumentMessage) -> Sequence[EmbeddedChunkMessage]:
        return [
            EmbeddedChunkMessage(
                chunk=ChunkMessage(metadata=message.metadata, subjects=chunk.subjects, text=chunk.text),
                vector=chunk.vector,
            )
            for chunk in message.chunks
        ]
