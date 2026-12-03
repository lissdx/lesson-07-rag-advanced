"""Tests of the embedding of the subject ingest, with a stub in place of the embedding strategy."""

from rag_advanced.ingest.ingest_pipeline.processors.embedding.strategy.embedding_strategy import EmbeddingStrategy
from rag_advanced.ingest.ingest_pipeline.processors.embedding.subject_embedding_processor_handler import (
    SubjectEmbeddingProcessorHandler,
)
from rag_advanced.ingest.ingest_pipeline.shared.messages.embedded_subject_chunk_message import (
    EmbeddedSubjectChunkMessage,
)
from rag_advanced.ingest.ingest_pipeline.shared.messages.subject_chunk_message import SubjectChunkMessage


class StubEmbeddingStrategy(EmbeddingStrategy):
    """Returns the length of each text as a one-element vector and keeps the texts it got."""

    def __init__(self) -> None:
        self.texts: list[str] = []

    def embed(self, text: str) -> tuple[float, ...]:
        self.texts.append(text)
        return (float(len(text)),)


def test_subject_embedding_processor_handler_handle_passes_the_subject_text_and_returns_its_vector():
    strategy = StubEmbeddingStrategy()
    subject_chunk = SubjectChunkMessage(name="travel", description="trips", text="travel: trips")
    embedded = SubjectEmbeddingProcessorHandler(strategy).handle(subject_chunk)
    assert strategy.texts == ["travel: trips"]
    assert embedded == EmbeddedSubjectChunkMessage(subject_chunk=subject_chunk, vector=(13.0,))
