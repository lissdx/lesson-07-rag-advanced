"""Tests of the OpenAI answering strategy and its factory.

The ordinary tests use StubOpenAIClient and call no model. The test marked
integration calls the real OpenAI API and runs only on Yuri's word.
"""

from datetime import date
from pathlib import Path
from types import SimpleNamespace

import pytest

from rag_advanced.db.collection_definition import Audience, FoundChunk
from rag_advanced.query.query_pipeline.processors.answering.strategy.answering_strategy_factory import (
    AnsweringStrategyFactory,
)
from rag_advanced.query.query_pipeline.processors.answering.strategy.openai_answering_strategy import (
    OpenAIAnsweringStrategy,
)
from rag_advanced.settings import load_secrets, load_settings

REPOSITORY_ROOT = Path(__file__).parents[6]
SETTINGS = load_settings(REPOSITORY_ROOT)
QUESTION = "How do promotions work?"


def found(source: str, text: str) -> FoundChunk:
    return FoundChunk(
        chunk_id=source,
        rank=1,
        text=text,
        source=source,
        corpus=source.split("/")[0],
        audience=Audience.ALL,
        last_updated=date(2025, 4, 13),
        subjects=(),
    )


KEPT = (
    found("handbook/making-a-career.md", "Promotion cycles run twice per year."),
    found("handbook/titles-for-QA.md", "A QA engineer moves from O3 to O4 with evidence."),
)


class StubOpenAIClient:
    """Answers responses.create with a fixed text and records the requests."""

    def __init__(self) -> None:
        self.requests: list[dict] = []
        self.responses = self

    def create(self, **request):
        self.requests.append(request)
        return SimpleNamespace(output_text="Promotion cycles run twice per year [handbook/making-a-career.md].")


def create_strategy(openai_client) -> OpenAIAnsweringStrategy:
    return OpenAIAnsweringStrategy(SETTINGS.query.answering, openai_client)


def test_openai_answering_strategy_answer_returns_the_output_text():
    answer = create_strategy(StubOpenAIClient()).answer(QUESTION, KEPT)
    assert answer == "Promotion cycles run twice per year [handbook/making-a-career.md]."


def test_openai_answering_strategy_answer_passes_the_settings_the_documents_in_order_and_the_question():
    client = StubOpenAIClient()
    create_strategy(client).answer(QUESTION, KEPT)
    [request] = client.requests
    assert request["model"] == "gpt-6-luna"
    assert request["reasoning"] == {"effort": "medium"}
    assert request["instructions"] == SETTINGS.query.answering.instructions
    assert request["input"] == (
        "Document: handbook/making-a-career.md\nPromotion cycles run twice per year.\n\n"
        "Document: handbook/titles-for-QA.md\nA QA engineer moves from O3 to O4 with evidence.\n\n"
        f"Question: {QUESTION}"
    )


def test_openai_answering_strategy_answer_says_no_document_with_no_kept_chunk():
    client = StubOpenAIClient()
    create_strategy(client).answer(QUESTION, ())
    assert client.requests[0]["input"] == f"Documents: none\n\nQuestion: {QUESTION}"


def test_answering_strategy_factory_create_returns_the_openai_strategy():
    assert isinstance(AnsweringStrategyFactory.create(SETTINGS, StubOpenAIClient()), OpenAIAnsweringStrategy)


@pytest.mark.integration
def test_openai_answering_strategy_answer_returns_a_text_from_openai():
    from openai import OpenAI as OpenAIClient

    load_secrets(SETTINGS.base_dir)
    with OpenAIClient() as client:
        answer = create_strategy(client).answer(QUESTION, KEPT)
    assert answer.strip()
