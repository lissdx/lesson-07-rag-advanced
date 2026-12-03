"""Tests of the collector of the subject ingest, with stubs in place of SubjectDatabase."""

import pytest

from rag_advanced.db.collection_definition import SubjectRecord
from rag_advanced.db.subject_database import SubjectsRefusedError
from rag_advanced.ingest.ingest_pipeline.collector.subject_insertion_collector_handler import (
    SubjectInsertionCollectorHandler,
    SubjectInsertionError,
)
from rag_advanced.ingest.ingest_pipeline.shared.messages.embedded_subject_chunk_message import (
    EmbeddedSubjectChunkMessage,
)
from rag_advanced.ingest.ingest_pipeline.shared.messages.subject_chunk_message import SubjectChunkMessage
from rag_advanced.ingest.ingest_pipeline.shared.messages.subject_entry import SubjectEntry

COLLECTION_NAME = "TestOtherSubject"
REFILL = (
    'The collection may be incomplete; run "uv run migrate subjects --recreate --weaviate-collection '
    'TestOtherSubject" first, then "uv run ingest subjects --weaviate-collection TestOtherSubject".'
)


def embedded(name: str, description: str, value: float) -> EmbeddedSubjectChunkMessage:
    text = f"{name.replace('_', ' ')}: {description}"
    return EmbeddedSubjectChunkMessage(
        subject_chunk=SubjectChunkMessage(name=name, description=description, text=text), vector=(value, value)
    )


MESSAGES = (
    embedded("pay_and_benefits", "compensation, insurance", 0.25),
    embedded("time_off_and_leave", "vacation, holidays", 0.5),
    embedded("managing_people", "1:1s, boundaries", 0.75),
)


class StubSubjectDatabase:
    """Stands in for SubjectDatabase: records the operations in `log` and the subjects in `records`, counts
    `records`."""

    def __init__(self) -> None:
        self.log: list[str] = []
        self.records: list[SubjectRecord] = []

    def insert_subjects(self, subjects) -> None:
        self.log.append("insert_subjects")
        self.records.extend(subjects)

    def count_subjects(self) -> int:
        self.log.append("count_subjects")
        return len(self.records)


class RefusingSubjectDatabase(StubSubjectDatabase):
    """Refuses one subject of every insert."""

    def insert_subjects(self, subjects) -> None:
        self.log.append("insert_subjects")
        raise SubjectsRefusedError(1, len(subjects), "vector lengths differ")


class MiscountingSubjectDatabase(StubSubjectDatabase):
    """Counts one subject fewer than it was given."""

    def count_subjects(self) -> int:
        self.log.append("count_subjects")
        return len(self.records) - 1


def collect(database: StubSubjectDatabase):
    collector = SubjectInsertionCollectorHandler(database, COLLECTION_NAME)
    for message in MESSAGES:
        collector.handle(message)
    return collector.finish()


def test_subject_insertion_collector_handler_handle_inserts_nothing():
    database = StubSubjectDatabase()
    collector = SubjectInsertionCollectorHandler(database, COLLECTION_NAME)
    for message in MESSAGES:
        collector.handle(message)
    assert database.log == []


def test_subject_insertion_collector_handler_finish_inserts_every_subject_once_in_order_and_counts():
    database = StubSubjectDatabase()
    collect(database)
    assert database.log == ["insert_subjects", "count_subjects"]
    assert database.records == [
        SubjectRecord(name="pay_and_benefits", description="compensation, insurance", vector=(0.25, 0.25)),
        SubjectRecord(name="time_off_and_leave", description="vacation, holidays", vector=(0.5, 0.5)),
        SubjectRecord(name="managing_people", description="1:1s, boundaries", vector=(0.75, 0.75)),
    ]


def test_subject_insertion_collector_handler_finish_returns_the_subjects_and_the_count():
    result = collect(StubSubjectDatabase())
    assert result.subjects == (
        SubjectEntry(name="pay_and_benefits", description="compensation, insurance"),
        SubjectEntry(name="time_off_and_leave", description="vacation, holidays"),
        SubjectEntry(name="managing_people", description="1:1s, boundaries"),
    )
    assert result.subject_count == 3


def test_subject_insertion_collector_handler_finish_raises_subject_insertion_error_for_a_refused_insert():
    database = RefusingSubjectDatabase()
    with pytest.raises(SubjectInsertionError) as caught:
        collect(database)
    message = str(caught.value)
    assert message.startswith("the subjects were not fully inserted: Weaviate refused 1 of 3 subjects")
    assert message.endswith(REFILL)
    assert isinstance(caught.value.__cause__, SubjectsRefusedError)
    assert database.log == ["insert_subjects"]


def test_subject_insertion_collector_handler_finish_raises_subject_insertion_error_for_a_count_that_differs():
    with pytest.raises(SubjectInsertionError) as caught:
        collect(MiscountingSubjectDatabase())
    assert str(caught.value) == f"the collection holds 2 subjects, but 3 were inserted. {REFILL}"
