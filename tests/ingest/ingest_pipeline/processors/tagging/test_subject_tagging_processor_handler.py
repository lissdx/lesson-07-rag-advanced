"""Tests of the subject tagging processor of ingest, which picks a document's subjects by vector, with a stub in
place of the subject database."""

import math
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
CHUNKS = (
    EmbeddedChunkText(text="# Promotion", vector=(2.0, 0.0)),
    EmbeddedChunkText(text="Promotion cycles run twice per year.", vector=(0.0, 1.0)),
)
DOCUMENT = EmbeddedDocumentMessage(metadata=METADATA, chunks=CHUNKS)


class StubSubjectDatabase:
    """Stands in for SubjectDatabase: answers every search with the given subjects and records each search in
    `requests` as (vector, limit)."""

    def __init__(self, found_subjects: tuple[FoundSubject, ...]) -> None:
        self.found_subjects = found_subjects
        self.requests: list[tuple[tuple[float, ...], int]] = []

    def search_by_vector(self, vector, limit: int) -> list[FoundSubject]:
        self.requests.append((tuple(vector), limit))
        return list(self.found_subjects)


def ingest_defaults(tagging_sector: float, tagging_min_subjects: int) -> IngestDefaults:
    return IngestDefaults(
        source=Path("/project/data"),
        subjects_source=Path("/project/data/subjects.json"),
        strategy="fixed_size",
        tagging_sector=tagging_sector,
        tagging_min_subjects=tagging_min_subjects,
    )


def found(*pairs: tuple[str, float]) -> tuple[FoundSubject, ...]:
    return tuple(FoundSubject(name, similarity) for name, similarity in pairs)


def tag(found_subjects, tagging_sector=0.04, tagging_min_subjects=3, subject_count=9, message=DOCUMENT):
    database = StubSubjectDatabase(found_subjects)
    handler = SubjectTaggingProcessorHandler(
        ingest_defaults(tagging_sector, tagging_min_subjects), database, subject_count
    )
    return handler.handle(message), database


def names_of(subjects) -> list[str]:
    return [subject.name for subject in subjects]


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


def test_subject_tagging_processor_handler_handle_searches_with_the_normalized_mean_of_the_normalized_chunks():
    _, database = tag(ONE_NEAR)
    [(vector, _)] = database.requests
    # (2, 0) and (0, 1) normalized are (1, 0) and (0, 1); their mean, normalized, is (√½, √½). A mean without
    # the normalization of each chunk, (1, 0.5), would point another way: (0.894…, 0.447…).
    assert vector == pytest.approx((math.sqrt(0.5), math.sqrt(0.5)))


def test_subject_tagging_processor_handler_handle_searches_over_every_subject_the_collection_holds():
    _, database = tag(ONE_NEAR, subject_count=7)
    assert [limit for _, limit in database.requests] == [7]


def test_subject_tagging_processor_handler_handle_keeps_a_sector_larger_than_the_minimum():
    tagged, _ = tag(FOUR_NEAR)
    assert names_of(tagged.subjects) == [
        "careers_titles_and_promotions",
        "managing_people",
        "performance_and_feedback",
        "company_culture_and_norms",
    ]


def test_subject_tagging_processor_handler_handle_fills_a_small_sector_up_to_the_minimum_by_similarity():
    tagged, _ = tag(ONE_NEAR)
    assert tagged.subjects == found(
        ("careers_titles_and_promotions", 0.52), ("managing_people", 0.47), ("performance_and_feedback", 0.44)
    )


def test_subject_tagging_processor_handler_handle_returns_every_subject_of_a_collection_smaller_than_the_minimum():
    tagged, _ = tag(found(("careers_titles_and_promotions", 0.5), ("pay_and_benefits", 0.2)), subject_count=2)
    assert names_of(tagged.subjects) == ["careers_titles_and_promotions", "pay_and_benefits"]


def test_subject_tagging_processor_handler_handle_keeps_only_the_best_with_a_sector_of_zero():
    tagged, _ = tag(ONE_NEAR, tagging_sector=0, tagging_min_subjects=1)
    assert names_of(tagged.subjects) == ["careers_titles_and_promotions"]


def test_subject_tagging_processor_handler_handle_keeps_a_subject_exactly_at_the_edge_of_the_sector():
    # 0.75 - 0.25 is 0.5 exactly in binary floating point.
    subjects = found(("careers_titles_and_promotions", 0.75), ("managing_people", 0.5), ("pay_and_benefits", 0.25))
    tagged, _ = tag(subjects, tagging_sector=0.25, tagging_min_subjects=1)
    assert names_of(tagged.subjects) == ["careers_titles_and_promotions", "managing_people"]


def test_subject_tagging_processor_handler_handle_orders_equal_similarities_by_name():
    subjects = found(("pay_and_benefits", 0.5), ("managing_people", 0.3), ("careers_titles_and_promotions", 0.5))
    tagged, _ = tag(subjects, tagging_sector=0, tagging_min_subjects=1)
    assert names_of(tagged.subjects) == ["careers_titles_and_promotions", "pay_and_benefits"]


def test_subject_tagging_processor_handler_handle_returns_the_same_subjects_for_the_same_message():
    first, _ = tag(FOUR_NEAR)
    second, _ = tag(FOUR_NEAR)
    assert first == second


def test_subject_tagging_processor_handler_handle_passes_the_metadata_and_the_chunks_on():
    tagged, _ = tag(ONE_NEAR)
    assert tagged.metadata == METADATA
    assert tagged.chunks == CHUNKS


def test_subject_tagging_processor_handler_handle_raises_subject_tagging_error_for_a_document_without_a_chunk():
    with pytest.raises(SubjectTaggingError, match=r"^manager_playbook/promotion.md: no chunk to tag$"):
        tag(ONE_NEAR, message=EmbeddedDocumentMessage(metadata=METADATA, chunks=()))


def test_subject_tagging_processor_handler_handle_raises_subject_tagging_error_when_the_search_finds_no_subject():
    with pytest.raises(
        SubjectTaggingError, match=r"^manager_playbook/promotion.md: the subject collection returned no subject$"
    ):
        tag(())
