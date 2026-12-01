"""Tests of the embedding processor of ingest, with a stub in place of the model."""

from datetime import date

from rag_advanced.db.collection_definition import Audience
from rag_advanced.ingest.ingest_pipeline.processors.embedding.embedding_processor_handler import EmbeddingProcessorHandler
from rag_advanced.ingest.ingest_pipeline.processors.embedding.strategy.embedding_strategy import EmbeddingStrategy
from rag_advanced.ingest.ingest_pipeline.shared.messages.chunk_message import ChunkMessage
from rag_advanced.ingest.ingest_pipeline.shared.messages.document_metadata import DocumentMetadata

CHUNK = ChunkMessage(
    metadata=DocumentMetadata(
        source="handbook/severance.md",
        corpus="handbook",
        audience=Audience.ALL,
        last_updated=date(2023, 11, 14),
    ),
    subjects=("severance_and_termination",),
    text="Severance depends on tenure.",
)


class StubEmbeddingStrategy(EmbeddingStrategy):
    """Returns the given vector and records the texts it was given."""

    def __init__(self, vector: tuple[float, ...]) -> None:
        self.vector = vector
        self.requests: list[str] = []

    def embed(self, text: str) -> tuple[float, ...]:
        self.requests.append(text)
        return self.vector


def test_embedding_processor_handler_handle_attaches_the_vector_of_the_chunk_text():
    strategy = StubEmbeddingStrategy((0.25, 0.5, 0.75))
    embedded = EmbeddingProcessorHandler(strategy).handle(CHUNK)
    assert embedded.chunk == CHUNK
    assert embedded.vector == (0.25, 0.5, 0.75)
    assert strategy.requests == ["Severance depends on tenure."]
