"""EmbeddingProcessorHandler, which gives each chunk its vector."""

from yapypl import ProcessorHandler

from rag_advanced.ingest.ingest_pipeline.processors.embedding.strategy.embedding_strategy import EmbeddingStrategy
from rag_advanced.ingest.ingest_pipeline.shared.messages.chunk_message import ChunkMessage
from rag_advanced.ingest.ingest_pipeline.shared.messages.embedded_chunk_message import EmbeddedChunkMessage


class EmbeddingProcessorHandler(ProcessorHandler[ChunkMessage, EmbeddedChunkMessage]):
    """Embeds the text of a chunk exactly as the collection will hold it."""

    def __init__(self, embedding_strategy: EmbeddingStrategy) -> None:
        super().__init__(name="embedding", description="gives each chunk the vector of its text")
        self._embedding_strategy = embedding_strategy

    def handle(self, message: ChunkMessage) -> EmbeddedChunkMessage:
        return EmbeddedChunkMessage(chunk=message, vector=self._embedding_strategy.embed(message.text))
