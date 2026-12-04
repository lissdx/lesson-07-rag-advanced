"""EmbeddingProcessorHandler, which gives every chunk of a document its vector."""

from yapypl import ProcessorHandler

from rag_advanced.ingest.ingest_pipeline.processors.embedding.strategy.embedding_strategy import EmbeddingStrategy
from rag_advanced.ingest.ingest_pipeline.shared.messages.chunked_document_message import ChunkedDocumentMessage
from rag_advanced.ingest.ingest_pipeline.shared.messages.embedded_chunk_text import EmbeddedChunkText
from rag_advanced.ingest.ingest_pipeline.shared.messages.embedded_document_message import EmbeddedDocumentMessage


class EmbeddingProcessorHandler(ProcessorHandler[ChunkedDocumentMessage, EmbeddedDocumentMessage]):
    """Embeds the text of each chunk of a document exactly as the collection will hold it, one request per chunk."""

    def __init__(self, embedding_strategy: EmbeddingStrategy) -> None:
        super().__init__(name="embedding", description="gives every chunk of a document the vector of its text")
        self._embedding_strategy = embedding_strategy

    def handle(self, message: ChunkedDocumentMessage) -> EmbeddedDocumentMessage:
        chunks = tuple(
            EmbeddedChunkText(text=text, vector=self._embedding_strategy.embed(text)) for text in message.chunk_texts
        )
        return EmbeddedDocumentMessage(metadata=message.metadata, chunks=chunks)
