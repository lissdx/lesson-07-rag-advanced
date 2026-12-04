"""Tests of the subject tagging processor of ingest, which picks the subjects of each chunk by its own vector, with a
stub in place of the subject database."""

from datetime import date
from pathlib import Path

import pytest

from rag_advanced.db.collection_definition import Audience, FoundSubject
from rag_advanced.ingest.ingest_pipeline.processors.tagging.subject_tagging_processor_handler import (
    SubjectTaggingError,
    SubjectTaggingProcessorHandler,
)
from rag_advanced.ingest.ingest_pipeline.shared.messages.document_metadata import DocumentMetadata
from rag_advanced.ingest.ingest_pipeline.shared.messages.embedded_chunk_text import EmbeddedChunkText
from rag_advanced.ingest.ingest_pipeline.shared.messages.embedded_document_message import EmbeddedDocumentMessage
from rag_advanced.settings import IngestDefaults

METADATA = DocumentMetadata(
    source="manager_playbook/promotion.md",
    corpus="manager_playbook",
    audience=Audience.MANAGER,
    last_updated=date(2024, 8, 5),
)
# Not of length 1: the tagging passes each vector as it is, since the cosine does not depend on its length.
FIRST_VECTOR = (2.0, 0.0)
SECOND_VECTOR = (0.0, 1.0)
THIRD_VECTOR = (0.6, 0.8)


def found(*pairs: tuple[str, float]) -> tuple[FoundSubject, ...]:
    return tuple(FoundSubject(name, similarity) for name, similarity in pairs)


def document(*vectors: tuple[float, ...]) -> EmbeddedDocumentMessage:
    chunks = tuple(EmbeddedChunkText(text=f"chunk {place}", vector=vector) for place, vector in enumerate(vectors, 1))
    return EmbeddedDocumentMessage(metadata=METADATA, chunks=chunks)


FOUR_NEAR = found(
    ("careers_titles_and_promotions", 0.50),
    ("managing_people", 0.49),
    ("performance_and_feedback", 0.48),
    ("company_culture_and_norms", 0.47),
    ("pay_and_benefits", 0.30),
)
ONE_NEAR = found(
    ("careers_titles_and_promotions", 0.52),
    ("managing_people", 0.47),
    ("performance_and_feedback", 0.44),
    ("pay_and_benefits", 0.30),
)
OTHER_NEAR = found(
    ("pay_and_benefits", 0.50),
    ("devices_security_and_systems", 0.49),
    ("careers_titles_and_promotions", 0.30),
)


class StubSubjectDatabase:
    """Stands in for SubjectDatabase: answers a search with the subjects given for its vector, `found_subjects` for
    any other vector, and records each search in `requests` as (vector, limit)."""

    def __init__(
        self,
        found_subjects: tuple[FoundSubject, ...],
        found_subjects_by_vector: dict[tuple[float, ...], tuple[FoundSubject, ...]] | None = None,
    ) -> None:
        self.found_subjects = found_subjects
        self.found_subjects_by_vector = found_subjects_by_vector or {}
        self.requests: list[tuple[tuple[float, ...], int]] = []

    def search_by_vector(self, vector, limit: int) -> list[FoundSubject]:
        self.requests.append((tuple(vector), limit))
        return list(self.found_subjects_by_vector.get(tuple(vector), self.found_subjects))


def ingest_defaults(tagging_sector: float, tagging_min_subjects: int) -> IngestDefaults:
    return IngestDefaults(
        source=Path("/project/data"),
        subjects_source=Path("/project/data/subjects.json"),
        strategy="fixed_size",
        tagging_sector=tagging_sector,
        tagging_min_subjects=tagging_min_subjects,
    )


def tag(
    found_subjects,
    found_subjects_by_vector=None,
    tagging_sector=0.04,
    tagging_min_subjects=2,
    subject_count=9,
    message=None,
):
    database = StubSubjectDatabase(found_subjects, found_subjects_by_vector)
    handler = SubjectTaggingProcessorHandler(
        ingest_defaults(tagging_sector, tagging_min_subjects), database, subject_count
    )
    return handler.handle(message if message is not None else document(FIRST_VECTOR)), database


def names_of(subjects) -> list[str]:
    return [subject.name for subject in subjects]


def test_subject_tagging_processor_handler_handle_searches_once_per_chunk_with_its_own_vector():
    _, database = tag(ONE_NEAR, subject_count=7, message=document(FIRST_VECTOR, SECOND_VECTOR, THIRD_VECTOR))
    assert database.requests == [(FIRST_VECTOR, 7), (SECOND_VECTOR, 7), (THIRD_VECTOR, 7)]


def test_subject_tagging_processor_handler_handle_tags_each_chunk_with_the_answer_to_its_own_vector():
    tagged, _ = tag(ONE_NEAR, {SECOND_VECTOR: OTHER_NEAR}, message=document(FIRST_VECTOR, SECOND_VECTOR))
    assert [names_of(chunk.subjects) for chunk in tagged.chunks] == [
        ["careers_titles_and_promotions", "managing_people"],
        ["pay_and_benefits", "devices_security_and_systems"],
    ]


def test_subject_tagging_processor_handler_handle_changes_only_the_subjects_of_the_chunk_whose_vector_changes():
    answers = {SECOND_VECTOR: OTHER_NEAR, THIRD_VECTOR: FOUR_NEAR}
    before, _ = tag(ONE_NEAR, answers, message=document(FIRST_VECTOR, SECOND_VECTOR))
    after, _ = tag(ONE_NEAR, answers, message=document(FIRST_VECTOR, THIRD_VECTOR))
    assert after.chunks[0].subjects == before.chunks[0].subjects
    assert after.chunks[1].subjects != before.chunks[1].subjects


def test_subject_tagging_processor_handler_handle_keeps_a_sector_larger_than_the_minimum():
    tagged, _ = tag(FOUR_NEAR)
    assert names_of(tagged.chunks[0].subjects) == [
        "careers_titles_and_promotions",
        "managing_people",
        "performance_and_feedback",
        "company_culture_and_norms",
    ]


def test_subject_tagging_processor_handler_handle_fills_a_small_sector_up_to_the_minimum_by_similarity():
    tagged, _ = tag(ONE_NEAR)
    assert tagged.chunks[0].subjects == found(("careers_titles_and_promotions", 0.52), ("managing_people", 0.47))


def test_subject_tagging_processor_handler_handle_returns_every_subject_of_a_collection_smaller_than_the_minimum():
    tagged, _ = tag(found(("careers_titles_and_promotions", 0.5)), subject_count=1)
    assert names_of(tagged.chunks[0].subjects) == ["careers_titles_and_promotions"]


def test_subject_tagging_processor_handler_handle_keeps_only_the_best_with_a_sector_of_zero():
    tagged, _ = tag(ONE_NEAR, tagging_sector=0, tagging_min_subjects=1)
    assert names_of(tagged.chunks[0].subjects) == ["careers_titles_and_promotions"]


def test_subject_tagging_processor_handler_handle_keeps_a_subject_exactly_at_the_edge_of_the_sector():
    # 0.75 - 0.25 is 0.5 exactly in binary floating point.
    subjects = found(("careers_titles_and_promotions", 0.75), ("managing_people", 0.5), ("pay_and_benefits", 0.25))
    tagged, _ = tag(subjects, tagging_sector=0.25, tagging_min_subjects=1)
    assert names_of(tagged.chunks[0].subjects) == ["careers_titles_and_promotions", "managing_people"]


def test_subject_tagging_processor_handler_handle_orders_equal_similarities_by_name():
    subjects = found(("pay_and_benefits", 0.5), ("managing_people", 0.3), ("careers_titles_and_promotions", 0.5))
    tagged, _ = tag(subjects, tagging_sector=0, tagging_min_subjects=1)
    assert names_of(tagged.chunks[0].subjects) == ["careers_titles_and_promotions", "pay_and_benefits"]


def test_subject_tagging_processor_handler_handle_passes_the_metadata_and_each_chunk_text_and_vector_on():
    message = document(FIRST_VECTOR, SECOND_VECTOR)
    tagged, _ = tag(ONE_NEAR, message=message)
    assert tagged.metadata == METADATA
    assert [(chunk.text, chunk.vector) for chunk in tagged.chunks] == [
        (chunk.text, chunk.vector) for chunk in message.chunks
    ]


def test_subject_tagging_processor_handler_handle_raises_subject_tagging_error_for_a_document_without_a_chunk():
    database = StubSubjectDatabase(ONE_NEAR)
    handler = SubjectTaggingProcessorHandler(ingest_defaults(0.04, 2), database, 9)
    with pytest.raises(SubjectTaggingError, match=r"^manager_playbook/promotion.md: no chunk to tag$"):
        handler.handle(EmbeddedDocumentMessage(metadata=METADATA, chunks=()))
    assert database.requests == []


def test_subject_tagging_processor_handler_handle_raises_subject_tagging_error_naming_the_chunk_whose_search_finds_no_subject():
    database = StubSubjectDatabase(ONE_NEAR, {SECOND_VECTOR: ()})
    handler = SubjectTaggingProcessorHandler(ingest_defaults(0.04, 2), database, 9)
    with pytest.raises(
        SubjectTaggingError,
        match=r"^manager_playbook/promotion.md, chunk 2: the subject collection returned no subject$",
    ):
        handler.handle(document(FIRST_VECTOR, SECOND_VECTOR, THIRD_VECTOR))
    assert [vector for vector, _ in database.requests] == [FIRST_VECTOR, SECOND_VECTOR]
