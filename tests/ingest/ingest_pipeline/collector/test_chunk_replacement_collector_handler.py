"""Tests of the collector of ingest, with stubs in place of ChunkDatabase."""

from datetime import date

import pytest

from rag_advanced.db.chunk_database import ChunksRefusedError
from rag_advanced.db.collection_definition import Audience, ChunkRecord
from rag_advanced.db.collection_hints import incomplete_collection_hint
from rag_advanced.ingest.ingest_pipeline.collector.chunk_replacement_collector_handler import (
    ChunkReplacementCollectorHandler,
    ChunkReplacementError,
    DocumentReport,
)
from rag_advanced.ingest.ingest_pipeline.shared.messages.chunk_message import ChunkMessage
from rag_advanced.ingest.ingest_pipeline.shared.messages.document_metadata import DocumentMetadata
from rag_advanced.ingest.ingest_pipeline.shared.messages.embedded_chunk_message import EmbeddedChunkMessage

PROMOTION = DocumentMetadata("manager_playbook/promotion.md", "manager_playbook", Audience.MANAGER, date(2024, 8, 5))
SEVERANCE = DocumentMetadata("handbook/severance.md", "handbook", Audience.ALL, date(2023, 11, 14))
PROMOTION_SUBJECTS = ("careers_titles_and_promotions",)
SEVERANCE_SUBJECTS = ("severance_and_termination", "pay_and_benefits")
COLLECTION_NAME = "TestOtherChunk"
RUN_AGAIN = incomplete_collection_hint(COLLECTION_NAME)


def embedded(metadata: DocumentMetadata, subjects: tuple[str, ...], text: str, value: float) -> EmbeddedChunkMessage:
    return EmbeddedChunkMessage(chunk=ChunkMessage(metadata, subjects, text), vector=(value, value))


MESSAGES = (
    embedded(SEVERANCE, SEVERANCE_SUBJECTS, "Severance depends on tenure.", 0.25),
    embedded(SEVERANCE, SEVERANCE_SUBJECTS, "It is paid in one sum.", 0.5),
    embedded(PROMOTION, PROMOTION_SUBJECTS, "Promotion cycles run twice per year.", 0.75),
)


class StubChunkDatabase:
    """Stands in for ChunkDatabase: records the operations in `log` and the chunks in `records`, counts `records`."""

    def __init__(self) -> None:
        self.log: list[str] = []
        self.records: list[ChunkRecord] = []

    def replace_chunks(self, chunks) -> None:
        self.log.append("replace_chunks")
        self.records = list(chunks)

    def count_chunks(self) -> int:
        self.log.append("count_chunks")
        return len(self.records)


class RefusingChunkDatabase(StubChunkDatabase):
    """Refuses one chunk of every write."""

    def replace_chunks(self, chunks) -> None:
        self.log.append("replace_chunks")
        raise ChunksRefusedError(1, len(chunks), "vector lengths differ")


class MiscountingChunkDatabase(StubChunkDatabase):
    """Counts one chunk fewer than it was given."""

    def count_chunks(self) -> int:
        self.log.append("count_chunks")
        return len(self.records) - 1


def collect(database: StubChunkDatabase):
    collector = ChunkReplacementCollectorHandler(database, COLLECTION_NAME)
    for message in MESSAGES:
        collector.handle(message)
    return collector.finish()


def test_chunk_replacement_collector_handler_finish_passes_every_record_once_in_order():
    database = StubChunkDatabase()
    collect(database)
    assert database.log == ["replace_chunks", "count_chunks"]
    assert database.records == [
        ChunkRecord(
            text="Severance depends on tenure.",
            source="handbook/severance.md",
            corpus="handbook",
            audience=Audience.ALL,
            last_updated=date(2023, 11, 14),
            subjects=SEVERANCE_SUBJECTS,
            vector=(0.25, 0.25),
        ),
        ChunkRecord(
            text="It is paid in one sum.",
            source="handbook/severance.md",
            corpus="handbook",
            audience=Audience.ALL,
            last_updated=date(2023, 11, 14),
            subjects=SEVERANCE_SUBJECTS,
            vector=(0.5, 0.5),
        ),
        ChunkRecord(
            text="Promotion cycles run twice per year.",
            source="manager_playbook/promotion.md",
            corpus="manager_playbook",
            audience=Audience.MANAGER,
            last_updated=date(2024, 8, 5),
            subjects=PROMOTION_SUBJECTS,
            vector=(0.75, 0.75),
        ),
    ]


def test_chunk_replacement_collector_handler_finish_returns_the_documents_and_the_count():
    result = collect(StubChunkDatabase())
    assert result.documents == (
        DocumentReport(metadata=SEVERANCE, subjects=SEVERANCE_SUBJECTS, chunk_count=2),
        DocumentReport(metadata=PROMOTION, subjects=PROMOTION_SUBJECTS, chunk_count=1),
    )
    assert result.chunk_count == 3


def test_chunk_replacement_collector_handler_handle_writes_nothing():
    database = StubChunkDatabase()
    collector = ChunkReplacementCollectorHandler(database, COLLECTION_NAME)
    for message in MESSAGES:
        collector.handle(message)
    assert database.log == []


def test_chunk_replacement_collector_handler_finish_raises_chunk_replacement_error_for_a_refused_write():
    with pytest.raises(ChunkReplacementError) as caught:
        collect(RefusingChunkDatabase())
    message = str(caught.value)
    assert "Weaviate refused 1 of 3 chunks" in message
    assert message.endswith(RUN_AGAIN)
    assert isinstance(caught.value.__cause__, ChunksRefusedError)


def test_chunk_replacement_collector_handler_finish_raises_chunk_replacement_error_for_a_count_that_differs():
    with pytest.raises(ChunkReplacementError) as caught:
        collect(MiscountingChunkDatabase())
    message = str(caught.value)
    assert "holds 2 chunks" in message
    assert "3 were written" in message
    assert message.endswith(RUN_AGAIN)
