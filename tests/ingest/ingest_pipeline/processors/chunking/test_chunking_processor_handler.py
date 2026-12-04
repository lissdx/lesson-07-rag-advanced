"""Tests of the chunking processor of ingest, with a stub in place of the chunking strategy."""

from dataclasses import fields
from datetime import date

from rag_advanced.db.collection_definition import Audience
from rag_advanced.ingest.ingest_pipeline.processors.chunking.chunking_processor_handler import ChunkingProcessorHandler
from rag_advanced.ingest.ingest_pipeline.processors.chunking.strategy.chunking_strategy import ChunkingStrategy
from rag_advanced.ingest.ingest_pipeline.shared.messages.chunked_document_message import ChunkedDocumentMessage
from rag_advanced.ingest.ingest_pipeline.shared.messages.document_message import DocumentMessage
from rag_advanced.ingest.ingest_pipeline.shared.messages.document_metadata import DocumentMetadata

METADATA = DocumentMetadata(
    source="handbook/severance.md",
    corpus="handbook",
    audience=Audience.ALL,
    last_updated=date(2023, 11, 14),
)
DOCUMENT = DocumentMessage(
    metadata=METADATA,
    text="# Severance\n\nSeverance depends on tenure. It is paid in one sum.\n",
)


class StubChunkingStrategy(ChunkingStrategy):
    """Returns the given chunk texts and records the document texts it was given."""

    def __init__(self, chunk_texts: list[str]) -> None:
        self.chunk_texts = chunk_texts
        self.requests: list[str] = []

    def chunk(self, document_text: str) -> list[str]:
        self.requests.append(document_text)
        return self.chunk_texts


def test_chunking_processor_handler_handle_returns_the_document_with_its_chunk_texts_in_order():
    strategy = StubChunkingStrategy(["# Severance", "Severance depends on tenure.", "It is paid in one sum."])
    chunked = ChunkingProcessorHandler(strategy).handle(DOCUMENT)
    assert chunked.metadata == METADATA
    assert chunked.chunk_texts == ("# Severance", "Severance depends on tenure.", "It is paid in one sum.")
    assert strategy.requests == [DOCUMENT.text]


def test_chunking_processor_handler_handle_returns_a_document_without_subjects():
    chunked = ChunkingProcessorHandler(StubChunkingStrategy(["Severance depends on tenure."])).handle(DOCUMENT)
    assert [field.name for field in fields(ChunkedDocumentMessage)] == ["metadata", "chunk_texts"]
    assert not hasattr(chunked, "subjects")


def test_chunking_processor_handler_handle_drops_empty_and_whitespace_only_chunks():
    strategy = StubChunkingStrategy(["", "Severance depends on tenure.", " \n\t", "It is paid in one sum."])
    chunked = ChunkingProcessorHandler(strategy).handle(DOCUMENT)
    assert chunked.chunk_texts == ("Severance depends on tenure.", "It is paid in one sum.")
