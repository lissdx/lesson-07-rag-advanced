"""Tests of the chunk collector of ingest, with stubs in place of ChunkDatabase."""

from datetime import date

import pytest

from rag_advanced.db.chunk_database import ChunksRefusedError
from rag_advanced.db.collection_definition import Audience, ChunkRecord, FoundSubject
from rag_advanced.ingest.ingest_pipeline.collector.chunk_insertion_collector_handler import (
    ChunkInsertionCollectorHandler,
    ChunkInsertionError,
    DocumentReport,
)
from rag_advanced.ingest.ingest_pipeline.shared.messages.chunk_message import ChunkMessage
from rag_advanced.ingest.ingest_pipeline.shared.messages.document_metadata import DocumentMetadata
from rag_advanced.ingest.ingest_pipeline.shared.messages.embedded_chunk_message import EmbeddedChunkMessage

PROMOTION = DocumentMetadata("manager_playbook/promotion.md", "manager_playbook", Audience.MANAGER, date(2024, 8, 5))
SEVERANCE = DocumentMetadata("handbook/severance.md", "handbook", Audience.ALL, date(2023, 11, 14))
PROMOTION_SUBJECTS = (FoundSubject("careers_titles_and_promotions", 0.52),)
SEVERANCE_SUBJECTS = (FoundSubject("severance_and_termination", 0.5), FoundSubject("pay_and_benefits", 0.47))
# The subjects of the second severance chunk, by its own vector: not those of the first.
SEVERANCE_PAY_SUBJECTS = (FoundSubject("pay_and_benefits", 0.51), FoundSubject("time_off_and_leave", 0.48))
COLLECTION_NAME = "TestOtherChunk"
REFILL = (
    'The collection may be incomplete; run "uv run migrate chunks --recreate --weaviate-collection TestOtherChunk" '
    'first, then "uv run ingest chunks --weaviate-collection TestOtherChunk".'
)


def embedded(
    metadata: DocumentMetadata, subjects: tuple[FoundSubject, ...], text: str, value: float
) -> EmbeddedChunkMessage:
    return EmbeddedChunkMessage(chunk=ChunkMessage(metadata, subjects, text), vector=(value, value))


MESSAGES = (
    embedded(SEVERANCE, SEVERANCE_SUBJECTS, "Severance depends on tenure.", 0.25),
    embedded(SEVERANCE, SEVERANCE_PAY_SUBJECTS, "It is paid in one sum.", 0.5),
    embedded(PROMOTION, PROMOTION_SUBJECTS, "Promotion cycles run twice per year.", 0.75),
)


class StubChunkDatabase:
    """Stands in for ChunkDatabase: records the operations in `log` and the chunks in `records`, counts `records`."""

    def __init__(self) -> None:
        self.log: list[str] = []
        self.records: list[ChunkRecord] = []

    def insert_chunks(self, chunks) -> None:
        self.log.append("insert_chunks")
        self.records.extend(chunks)

    def count_chunks(self) -> int:
        self.log.append("count_chunks")
        return len(self.records)


class RefusingChunkDatabase(StubChunkDatabase):
    """Refuses one chunk of every insert."""

    def insert_chunks(self, chunks) -> None:
        self.log.append("insert_chunks")
        raise ChunksRefusedError(1, len(chunks), "vector lengths differ")


class MiscountingChunkDatabase(StubChunkDatabase):
    """Counts one chunk fewer than were inserted."""

    def count_chunks(self) -> int:
        self.log.append("count_chunks")
        return len(self.records) - 1


def collect(database: StubChunkDatabase):
    collector = ChunkInsertionCollectorHandler(database, COLLECTION_NAME)
    for message in MESSAGES:
        collector.handle(message)
    return collector.finish()


def test_chunk_insertion_collector_handler_finish_inserts_every_record_once_in_order_with_its_own_subjects_and_counts():
    database = StubChunkDatabase()
    collect(database)
    assert database.log == ["insert_chunks", "count_chunks"]
    assert database.records == [
        ChunkRecord(
            text="Severance depends on tenure.",
            source="handbook/severance.md",
            corpus="handbook",
            audience=Audience.ALL,
            last_updated=date(2023, 11, 14),
            subjects=("severance_and_termination", "pay_and_benefits"),
            vector=(0.25, 0.25),
        ),
        ChunkRecord(
            text="It is paid in one sum.",
            source="handbook/severance.md",
            corpus="handbook",
            audience=Audience.ALL,
            last_updated=date(2023, 11, 14),
            subjects=("pay_and_benefits", "time_off_and_leave"),
            vector=(0.5, 0.5),
        ),
        ChunkRecord(
            text="Promotion cycles run twice per year.",
            source="manager_playbook/promotion.md",
            corpus="manager_playbook",
            audience=Audience.MANAGER,
            last_updated=date(2024, 8, 5),
            subjects=("careers_titles_and_promotions",),
            vector=(0.75, 0.75),
        ),
    ]


def test_chunk_insertion_collector_handler_finish_returns_the_documents_with_the_subjects_of_each_chunk_and_the_count():
    result = collect(StubChunkDatabase())
    assert result.documents == (
        DocumentReport(
            metadata=SEVERANCE,
            chunk_subjects=(("severance_and_termination", "pay_and_benefits"), ("pay_and_benefits", "time_off_and_leave")),
        ),
        DocumentReport(metadata=PROMOTION, chunk_subjects=(("careers_titles_and_promotions",),)),
    )
    assert [report.chunk_count for report in result.documents] == [2, 1]
    assert result.chunk_count == 3


def test_chunk_insertion_collector_handler_handle_writes_nothing():
    database = StubChunkDatabase()
    collector = ChunkInsertionCollectorHandler(database, COLLECTION_NAME)
    for message in MESSAGES:
        collector.handle(message)
    assert database.log == []


def test_chunk_insertion_collector_handler_finish_raises_chunk_insertion_error_for_a_refused_insert():
    with pytest.raises(ChunkInsertionError) as caught:
        collect(RefusingChunkDatabase())
    message = str(caught.value)
    assert message.startswith("the chunks were not fully inserted: Weaviate refused 1 of 3 chunks")
    assert message.endswith(REFILL)
    assert isinstance(caught.value.__cause__, ChunksRefusedError)


def test_chunk_insertion_collector_handler_finish_raises_chunk_insertion_error_for_a_count_that_differs():
    with pytest.raises(ChunkInsertionError) as caught:
        collect(MiscountingChunkDatabase())
    message = str(caught.value)
    assert "the collection holds 2 chunks, but 3 were inserted" in message
    assert message.endswith(REFILL)
