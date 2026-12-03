"""SubjectInsertionCollectorHandler, which inserts the subjects of the run into the empty subject collection."""

from dataclasses import dataclass

from yapypl import CollectorHandler

from rag_advanced.db.collection_definition import CollectionKind, SubjectRecord
from rag_advanced.db.collection_hints import incomplete_collection_hint
from rag_advanced.db.subject_database import SubjectDatabase
from rag_advanced.ingest.ingest_pipeline.shared.messages.embedded_subject_chunk_message import (
    EmbeddedSubjectChunkMessage,
)
from rag_advanced.ingest.ingest_pipeline.shared.messages.subject_entry import SubjectEntry


@dataclass(frozen=True)
class SubjectIngestResult:
    """The result of a run: its subjects in the order of the file, and the subjects the collection holds."""

    subjects: tuple[SubjectEntry, ...]
    subject_count: int  # read back from the collection after the insert


class SubjectInsertionError(Exception):
    """The insert of the subjects failed or left another number of subjects than was inserted."""


class SubjectInsertionCollectorHandler(CollectorHandler[EmbeddedSubjectChunkMessage, SubjectIngestResult]):
    """Keeps every subject of the run and, once the input has ended, inserts them into the empty collection.

    yapypl calls `finish` only when every message has passed every step, never after a failure, so a run that
    fails before the end leaves the collection as it was, empty. It deletes and replaces nothing.
    """

    def __init__(self, subject_database: SubjectDatabase, collection_name: str) -> None:
        super().__init__(name="subject-insertion", description="inserts the subjects of the run into the collection")
        self._subject_database = subject_database
        # The collection the database writes; after a failed insert it is not empty, so the way back is the refill.
        self._refill = incomplete_collection_hint(CollectionKind.SUBJECTS, collection_name)
        self._records: list[SubjectRecord] = []
        self._subjects: list[SubjectEntry] = []

    def handle(self, message: EmbeddedSubjectChunkMessage) -> None:
        subject_chunk = message.subject_chunk
        self._records.append(
            SubjectRecord(name=subject_chunk.name, description=subject_chunk.description, vector=message.vector)
        )
        self._subjects.append(SubjectEntry(name=subject_chunk.name, description=subject_chunk.description))

    def finish(self) -> SubjectIngestResult:
        try:
            self._subject_database.insert_subjects(self._records)
            stored_count = self._subject_database.count_subjects()
        except Exception as error:
            raise SubjectInsertionError(f"the subjects were not fully inserted: {error}. {self._refill}") from error
        if stored_count != len(self._records):
            raise SubjectInsertionError(
                f"the collection holds {stored_count} subjects, but {len(self._records)} were inserted. {self._refill}"
            )
        return SubjectIngestResult(subjects=tuple(self._subjects), subject_count=stored_count)
