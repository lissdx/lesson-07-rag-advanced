"""Tests of the embedding processor of ingest, with a stub in place of the model."""

from datetime import date

from rag_advanced.db.collection_definition import Audience
from rag_advanced.ingest.ingest_pipeline.processors.embedding.embedding_processor_handler import EmbeddingProcessorHandler
from rag_advanced.ingest.ingest_pipeline.processors.embedding.strategy.embedding_strategy import EmbeddingStrategy
from rag_advanced.ingest.ingest_pipeline.shared.messages.chunked_document_message import ChunkedDocumentMessage
from rag_advanced.ingest.ingest_pipeline.shared.messages.document_metadata import DocumentMetadata
from rag_advanced.ingest.ingest_pipeline.shared.messages.embedded_chunk_text import EmbeddedChunkText

METADATA = DocumentMetadata(
    source="handbook/severance.md",
    corpus="handbook",
    audience=Audience.ALL,
    last_updated=date(2023, 11, 14),
)
DOCUMENT = ChunkedDocumentMessage(
    metadata=METADATA,
    chunk_texts=("# Severance", "Severance depends on tenure.", "It is paid in one sum."),
)


class StubEmbeddingStrategy(EmbeddingStrategy):
    """Returns a vector made from the length of the text and records the texts it was given."""

    def __init__(self) -> None:
        self.requests: list[str] = []

    def embed(self, text: str) -> tuple[float, ...]:
        self.requests.append(text)
        return (float(len(text)), 1.0)


def test_embedding_processor_handler_handle_asks_the_strategy_once_per_chunk_in_order():
    strategy = StubEmbeddingStrategy()
    EmbeddingProcessorHandler(strategy).handle(DOCUMENT)
    assert strategy.requests == list(DOCUMENT.chunk_texts)


def test_embedding_processor_handler_handle_returns_each_chunk_text_with_its_vector():
    embedded = EmbeddingProcessorHandler(StubEmbeddingStrategy()).handle(DOCUMENT)
    assert embedded.metadata == METADATA
    assert embedded.chunks == (
        EmbeddedChunkText(text="# Severance", vector=(11.0, 1.0)),
        EmbeddedChunkText(text="Severance depends on tenure.", vector=(28.0, 1.0)),
        EmbeddedChunkText(text="It is paid in one sum.", vector=(22.0, 1.0)),
    )
