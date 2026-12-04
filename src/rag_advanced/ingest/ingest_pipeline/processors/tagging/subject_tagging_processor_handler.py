"""SubjectTaggingProcessorHandler, which tags each chunk with the subjects nearest to its own vector.

The method is the one `evals/EXPERIMENTS.md`, section 9, measured with
`evals/experiments/scripts/chunk_only_variants.py` ("chunk min 2"): the subject
collection is searched with each chunk's vector over every subject it holds; the
chunk takes the subjects within the sector `tagging_sector` of its best one, and
the best ones up to `tagging_min_subjects` when the sector holds fewer. A
paragraph on a topic apart from its document's gets the subjects of its own
text. This module is the one owner of that rule (stage 7 design D5). It calls no
model, so the handler holds no strategy.
"""

from collections.abc import Sequence

from yapypl import ProcessorHandler

from rag_advanced.db.collection_definition import FoundSubject
from rag_advanced.db.subject_database import SubjectDatabase
from rag_advanced.ingest.ingest_pipeline.shared.messages.embedded_chunk_text import EmbeddedChunkText
from rag_advanced.ingest.ingest_pipeline.shared.messages.embedded_document_message import EmbeddedDocumentMessage
from rag_advanced.ingest.ingest_pipeline.shared.messages.tagged_chunk_text import TaggedChunkText
from rag_advanced.ingest.ingest_pipeline.shared.messages.tagged_document_message import TaggedDocumentMessage
from rag_advanced.settings import IngestDefaults


class SubjectTaggingError(Exception):
    """A document cannot be tagged: it has no chunk, or the search for one of its chunks returned no subject."""


class SubjectTaggingProcessorHandler(ProcessorHandler[EmbeddedDocumentMessage, TaggedDocumentMessage]):
    """Tags each chunk of a document with the subjects nearest to its own vector: the sector of tagging_sector
    around its best subject, at least tagging_min_subjects. Calls no model."""

    def __init__(
        self, ingest_defaults_settings: IngestDefaults, subject_database: SubjectDatabase, subject_count: int
    ) -> None:
        super().__init__(name="subject-tagging", description="tags each chunk with the subjects nearest to it")
        self._tagging_sector = ingest_defaults_settings.tagging_sector
        self._tagging_min_subjects = ingest_defaults_settings.tagging_min_subjects
        self._subject_database = subject_database
        # Every subject the collection holds, as the check before the run counted them: the limit of each search.
        self._subject_count = subject_count

    def handle(self, message: EmbeddedDocumentMessage) -> TaggedDocumentMessage:
        source = message.metadata.source
        if not message.chunks:
            raise SubjectTaggingError(f"{source}: no chunk to tag")
        chunks = tuple(self._tagged(source, place, chunk) for place, chunk in enumerate(message.chunks, start=1))
        return TaggedDocumentMessage(metadata=message.metadata, chunks=chunks)

    def _tagged(self, source: str, place: int, chunk: EmbeddedChunkText) -> TaggedChunkText:
        """The chunk with the subjects nearest to its vector, as the embedding gave it: the cosine does not depend on
        the length of the vector. `place` counts the chunks of the document from 1."""
        found_subjects = self._subject_database.search_by_vector(chunk.vector, self._subject_count)
        if not found_subjects:
            raise SubjectTaggingError(f"{source}, chunk {place}: the subject collection returned no subject")
        subjects = _subjects_of(found_subjects, self._tagging_sector, self._tagging_min_subjects)
        return TaggedChunkText(text=chunk.text, vector=chunk.vector, subjects=subjects)


def _subjects_of(
    found_subjects: Sequence[FoundSubject], tagging_sector: float, tagging_min_subjects: int
) -> tuple[FoundSubject, ...]:
    """The sector around the best subject, filled up to tagging_min_subjects; the most similar first, equal
    similarities in the order of their names."""
    ranked = sorted(found_subjects, key=lambda subject: (-subject.similarity, subject.name))
    edge = ranked[0].similarity - tagging_sector
    sector = [subject for subject in ranked if subject.similarity >= edge]
    if len(sector) < tagging_min_subjects:
        return tuple(ranked[:tagging_min_subjects])
    return tuple(sector)
