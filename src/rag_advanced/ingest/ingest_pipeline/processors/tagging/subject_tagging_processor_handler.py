"""SubjectTaggingProcessorHandler, which tags each document with the subjects nearest to its chunk vectors.

The method is the one `evals/experiments/scripts/copy_with_vector_subjects.py`
measured (`evals/EXPERIMENTS.md`, sections 6 to 8): the document vector is the
mean of its chunk vectors, each normalized, normalized itself; the subject
collection is searched with it over every subject it holds; the document takes
the subjects within the sector `tagging_sector` of the best one, and the best
ones up to `tagging_min_subjects` when the sector holds fewer. This module is
the one owner of that rule (stage 7 design D5). It calls no model, so the
handler holds no strategy.
"""

import math
from collections.abc import Sequence

from yapypl import ProcessorHandler

from rag_advanced.db.collection_definition import FoundSubject
from rag_advanced.db.subject_database import SubjectDatabase
from rag_advanced.ingest.ingest_pipeline.shared.messages.embedded_document_message import EmbeddedDocumentMessage
from rag_advanced.ingest.ingest_pipeline.shared.messages.tagged_document_message import TaggedDocumentMessage
from rag_advanced.settings import IngestDefaults


class SubjectTaggingError(Exception):
    """A document cannot be tagged: it has no chunk, or the search of the subject collection returned no subject."""


class SubjectTaggingProcessorHandler(ProcessorHandler[EmbeddedDocumentMessage, TaggedDocumentMessage]):
    """Tags a document with the subjects nearest to its document vector: the sector of tagging_sector around the
    best subject, at least tagging_min_subjects. Calls no model."""

    def __init__(
        self, ingest_defaults_settings: IngestDefaults, subject_database: SubjectDatabase, subject_count: int
    ) -> None:
        super().__init__(name="subject-tagging", description="tags each document with the subjects nearest to it")
        self._tagging_sector = ingest_defaults_settings.tagging_sector
        self._tagging_min_subjects = ingest_defaults_settings.tagging_min_subjects
        self._subject_database = subject_database
        # Every subject the collection holds, as the check before the run counted them: the limit of each search.
        self._subject_count = subject_count

    def handle(self, message: EmbeddedDocumentMessage) -> TaggedDocumentMessage:
        source = message.metadata.source
        if not message.chunks:
            raise SubjectTaggingError(f"{source}: no chunk to tag")
        document_vector = _document_vector([chunk.vector for chunk in message.chunks])
        found_subjects = self._subject_database.search_by_vector(document_vector, self._subject_count)
        if not found_subjects:
            raise SubjectTaggingError(f"{source}: the subject collection returned no subject")
        subjects = _subjects_of(found_subjects, self._tagging_sector, self._tagging_min_subjects)
        return TaggedDocumentMessage(metadata=message.metadata, chunks=message.chunks, subjects=subjects)


def _normalized(vector: Sequence[float]) -> tuple[float, ...]:
    """`vector` divided by its length."""
    length = math.sqrt(sum(value * value for value in vector))
    return tuple(value / length for value in vector)


def _document_vector(chunk_vectors: Sequence[Sequence[float]]) -> tuple[float, ...]:
    """The mean of the chunk vectors, each normalized, normalized itself. The script normalizes the sum without
    dividing it; both point the same way."""
    total = [0.0] * len(chunk_vectors[0])
    for vector in chunk_vectors:
        total = [sum_value + value for sum_value, value in zip(total, _normalized(vector), strict=True)]
    return _normalized([value / len(chunk_vectors) for value in total])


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
