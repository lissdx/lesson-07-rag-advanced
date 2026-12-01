"""ChunkingProcessorHandler, which cuts each document into the texts of its chunks."""

from yapypl import ProcessorHandler

from rag_advanced.ingest.ingest_pipeline.processors.chunking.strategy.chunking_strategy import ChunkingStrategy
from rag_advanced.ingest.ingest_pipeline.shared.messages.chunked_document_message import ChunkedDocumentMessage
from rag_advanced.ingest.ingest_pipeline.shared.messages.tagged_document_message import TaggedDocumentMessage


class ChunkingProcessorHandler(ProcessorHandler[TaggedDocumentMessage, ChunkedDocumentMessage]):
    """Cuts a document with its chunking strategy and keeps the chunk texts that are not blank."""

    def __init__(self, chunking_strategy: ChunkingStrategy) -> None:
        super().__init__(name="chunking", description="cuts each document into the texts of its chunks")
        self._chunking_strategy = chunking_strategy

    def handle(self, message: TaggedDocumentMessage) -> ChunkedDocumentMessage:
        # The embedding model refuses an empty input, so a blank chunk is dropped here.
        chunk_texts = tuple(text for text in self._chunking_strategy.chunk(message.text) if text.strip())
        return ChunkedDocumentMessage(metadata=message.metadata, subjects=message.subjects, chunk_texts=chunk_texts)
