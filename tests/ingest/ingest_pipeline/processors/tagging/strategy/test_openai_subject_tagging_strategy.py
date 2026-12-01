"""Tests of the OpenAI subject tagging strategy and its factory.

The ordinary tests use StubOpenAIClient and call no model. The test marked
integration calls the real OpenAI API and runs only on Yuri's word.
"""

from pathlib import Path
from types import SimpleNamespace

import pytest

from rag_advanced.ingest.ingest_pipeline.processors.tagging.strategy.openai_subject_tagging_strategy import (
    OpenAISubjectTaggingStrategy,
)
from rag_advanced.ingest.ingest_pipeline.processors.tagging.strategy.subject_tagging_strategy_factory import (
    SubjectTaggingStrategyFactory,
)
from rag_advanced.settings import load_secrets, load_settings

REPOSITORY_ROOT = Path(__file__).parents[6]
SETTINGS = load_settings(REPOSITORY_ROOT)
DOCUMENT_TEXT = "# Promotion\n\nPromotion cycles run twice per year.\n"


class StubOpenAIClient:
    """Answers responses.parse with the given parsed output and records the requests."""

    def __init__(self, parsed_subjects: list[str] | None) -> None:
        self.parsed_subjects = parsed_subjects
        self.requests: list[dict] = []
        self.responses = self

    def parse(self, **request):
        self.requests.append(request)
        if self.parsed_subjects is None:
            return SimpleNamespace(output_parsed=None)
        return SimpleNamespace(output_parsed=request["text_format"](subjects=self.parsed_subjects))


def create_strategy(openai_client) -> OpenAISubjectTaggingStrategy:
    return OpenAISubjectTaggingStrategy(SETTINGS.ingest.tagging, SETTINGS.subjects.names, openai_client)


def test_openai_subject_tagging_strategy_tag_returns_the_parsed_subjects():
    client = StubOpenAIClient(["managing_people", "careers_titles_and_promotions"])
    assert create_strategy(client).tag(DOCUMENT_TEXT) == ("managing_people", "careers_titles_and_promotions")


def test_openai_subject_tagging_strategy_tag_passes_the_settings_and_the_document():
    client = StubOpenAIClient(["managing_people"])
    create_strategy(client).tag(DOCUMENT_TEXT)
    [request] = client.requests
    assert request["model"] == "gpt-6-luna"
    assert request["reasoning"] == {"effort": "xhigh"}
    assert request["instructions"] == SETTINGS.ingest.tagging.instructions
    names = "\n".join(SETTINGS.subjects.names)
    assert request["input"] == f"Subjects:\n{names}\n\nDocument:\n{DOCUMENT_TEXT}"


def test_openai_subject_tagging_strategy_tag_passes_the_vocabulary_as_the_enum_of_the_schema():
    client = StubOpenAIClient(["managing_people"])
    create_strategy(client).tag(DOCUMENT_TEXT)
    schema = client.requests[0]["text_format"].model_json_schema()
    assert schema["properties"]["subjects"]["items"]["enum"] == list(SETTINGS.subjects.names)


def test_openai_subject_tagging_strategy_tag_returns_nothing_for_a_refusal():
    assert create_strategy(StubOpenAIClient(None)).tag(DOCUMENT_TEXT) == ()


def test_subject_tagging_strategy_factory_create_returns_the_openai_strategy():
    strategy = SubjectTaggingStrategyFactory.create(SETTINGS, StubOpenAIClient(["managing_people"]))
    assert isinstance(strategy, OpenAISubjectTaggingStrategy)


@pytest.mark.integration
def test_openai_subject_tagging_strategy_tag_returns_subjects_of_the_vocabulary_from_openai():
    from openai import OpenAI as OpenAIClient

    load_secrets(SETTINGS.base_dir)
    text = (REPOSITORY_ROOT / "data" / "manager_playbook" / "promotion.md").read_text(encoding="utf-8")
    with OpenAIClient() as client:
        subjects = create_strategy(client).tag(text)
    assert 1 <= len(subjects) <= 3
    assert set(subjects) <= set(SETTINGS.subjects.names)
