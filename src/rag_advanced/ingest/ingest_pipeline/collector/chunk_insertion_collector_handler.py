"""ChunkInsertionCollectorHandler, which inserts the chunks of the run into the empty chunk collection."""

from dataclasses import dataclass

from yapypl import CollectorHandler

from rag_advanced.db.chunk_database import ChunkDatabase
from rag_advanced.db.collection_definition import ChunkRecord, CollectionKind
from rag_advanced.db.collection_hints import incomplete_collection_hint
from rag_advanced.ingest.ingest_pipeline.shared.messages.document_metadata import DocumentMetadata
from rag_advanced.ingest.ingest_pipeline.shared.messages.embedded_chunk_message import EmbeddedChunkMessage


@dataclass(frozen=True)
class DocumentReport:
    """What the run wrote for one document: its metadata and the names of each chunk's subjects, in the order of the
    chunks."""

    metadata: DocumentMetadata
    chunk_subjects: tuple[tuple[str, ...], ...]

    @property
    def chunk_count(self) -> int:
        return len(self.chunk_subjects)


@dataclass(frozen=True)
class IngestResult:
    """The result of a run: its documents in the order of their sources, and the chunks the collection holds."""

    documents: tuple[DocumentReport, ...]
    chunk_count: int  # read back from the collection after the insert


class ChunkInsertionError(Exception):
    """The insert of the chunks failed or left another number of chunks than was inserted."""


class ChunkInsertionCollectorHandler(CollectorHandler[EmbeddedChunkMessage, IngestResult]):
    """Keeps every chunk of the run and, once the input has ended, inserts them into the empty collection.

    yapypl calls `finish` only when every message has passed every step, never after a failure, so a run that
    fails before the end leaves the collection as it was, empty.
    """

    def __init__(self, chunk_database: ChunkDatabase, collection_name: str) -> None:
        super().__init__(name="chunk-insertion", description="inserts the chunks of the run into the empty collection")
        self._chunk_database = chunk_database
        # The collection the database writes; ingest only inserts, so a failed write needs the refill.
        self._refill = incomplete_collection_hint(CollectionKind.CHUNKS, collection_name)
        self._records: list[ChunkRecord] = []
        self._documents: dict[str, DocumentReport] = {}  # by source, in the order the chunks came

    def handle(self, message: EmbeddedChunkMessage) -> None:
        chunk = message.chunk
        metadata = chunk.metadata
        record = ChunkRecord(
            text=chunk.text,
            source=metadata.source,
            corpus=metadata.corpus,
            audience=metadata.audience,
            last_updated=metadata.last_updated,
            subjects=tuple(subject.name for subject in chunk.subjects),
            vector=message.vector,
        )
        self._records.append(record)
        known = self._documents.get(metadata.source)
        chunk_subjects = known.chunk_subjects if known is not None else ()
        self._documents[metadata.source] = DocumentReport(metadata, (*chunk_subjects, record.subjects))

    def finish(self) -> IngestResult:
        try:
            self._chunk_database.insert_chunks(self._records)
            stored_count = self._chunk_database.count_chunks()
        except Exception as error:
            raise ChunkInsertionError(f"the chunks were not fully inserted: {error}. {self._refill}") from error
        if stored_count != len(self._records):
            raise ChunkInsertionError(
                f"the collection holds {stored_count} chunks, but {len(self._records)} were inserted. {self._refill}"
            )
        return IngestResult(documents=tuple(self._documents.values()), chunk_count=stored_count)
