"""Tests of the subject tagging processor of ingest, with a stub in place of the model."""

from datetime import date

import pytest

from rag_advanced.db.collection_definition import Audience
from rag_advanced.ingest.ingest_pipeline.processors.tagging.strategy.subject_tagging_strategy import (
    SubjectTaggingStrategy,
)
from rag_advanced.ingest.ingest_pipeline.processors.tagging.subject_tagging_processor_handler import (
    SubjectTaggingError,
    SubjectTaggingProcessorHandler,
)
from rag_advanced.ingest.ingest_pipeline.shared.messages.document_message import DocumentMessage
from rag_advanced.ingest.ingest_pipeline.shared.messages.document_metadata import DocumentMetadata
from rag_advanced.settings import Subjects

SUBJECTS = Subjects(names=("pay_and_benefits", "time_off_and_leave", "careers_titles_and_promotions", "managing_people"))
METADATA = DocumentMetadata(
    source="manager_playbook/promotion.md",
    corpus="manager_playbook",
    audience=Audience.MANAGER,
    last_updated=date(2024, 8, 5),
)
DOCUMENT = DocumentMessage(metadata=METADATA, text="# Promotion\n\nPromotion cycles run twice per year.\n")


class StubSubjectTaggingStrategy(SubjectTaggingStrategy):
    """Returns the given answer and records the document texts it was given."""

    def __init__(self, answer: tuple[str, ...]) -> None:
        self.answer = answer
        self.requests: list[str] = []

    def tag(self, document_text: str) -> tuple[str, ...]:
        self.requests.append(document_text)
        return self.answer


def tag(answer: tuple[str, ...]):
    return SubjectTaggingProcessorHandler(SUBJECTS, StubSubjectTaggingStrategy(answer)).handle(DOCUMENT)


@pytest.mark.parametrize(
    "answer",
    [
        ("careers_titles_and_promotions",),
        ("managing_people", "careers_titles_and_promotions"),
        ("managing_people", "careers_titles_and_promotions", "pay_and_benefits"),
    ],
)
def test_subject_tagging_processor_handler_handle_returns_the_subjects_in_the_model_order(answer):
    tagged = tag(answer)
    assert tagged.subjects == answer
    assert tagged.metadata == METADATA
    assert tagged.text == DOCUMENT.text


def test_subject_tagging_processor_handler_handle_passes_the_document_text_to_the_strategy():
    strategy = StubSubjectTaggingStrategy(("managing_people",))
    SubjectTaggingProcessorHandler(SUBJECTS, strategy).handle(DOCUMENT)
    assert strategy.requests == [DOCUMENT.text]


@pytest.mark.parametrize(
    "answer",
    [
        (),
        ("pay_and_benefits", "time_off_and_leave", "careers_titles_and_promotions", "managing_people"),
        ("managing_people", "managing_people"),
        ("managing_people", "office_parties"),
    ],
)
def test_subject_tagging_processor_handler_handle_raises_subject_tagging_error_for_an_invalid_answer(answer):
    with pytest.raises(SubjectTaggingError) as caught:
        tag(answer)
    message = str(caught.value)
    assert message.startswith("manager_playbook/promotion.md: the tagging model returned ")
    assert repr(answer) in message
    assert message.endswith("expected one to three different names of [subjects]")
