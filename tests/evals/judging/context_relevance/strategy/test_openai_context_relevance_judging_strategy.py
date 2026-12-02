"""Tests of the OpenAI context relevance judging strategy and its factory.

The ordinary tests use StubOpenAIClient and call no model. The test marked
integration calls the real OpenAI API and runs only on Yuri's word.
"""

from datetime import date
from pathlib import Path
from types import SimpleNamespace

import pytest

from evals.judging.context_relevance.strategy.context_relevance_judging_strategy_factory import (
    ContextRelevanceJudgingStrategyFactory,
)
from evals.judging.context_relevance.strategy.openai_context_relevance_judging_strategy import (
    OpenAIContextRelevanceJudgingStrategy,
)
from evals.judging.verdicts import ItemVerdict
from rag_advanced.db.collection_definition import Audience, FoundChunk
from rag_advanced.settings import load_secrets, load_settings

REPOSITORY_ROOT = Path(__file__).parents[5]
SETTINGS = load_settings(REPOSITORY_ROOT)
QUESTION = "How much severance do I get after 3 years?"


def kept(source: str, text: str) -> FoundChunk:
    return FoundChunk(
        chunk_id=source,
        rank=1,
        text=text,
        source=source,
        corpus=source.split("/")[0],
        audience=Audience.ALL,
        last_updated=date(2024, 1, 29),
        subjects=(),
    )


KEPT = (
    kept("handbook/severance.md", "The base is 4 weeks of pay, plus 2 weeks per completed year."),
    kept("handbook/managing-work-devices.md", "Return the laptop within five business days."),
    kept("handbook/benefits-and-perks.md", "Vacation rolls over, capped at 27 days."),
)


class StubOpenAIClient:
    """Answers responses.parse with the given fields, None for a refusal, and records the requests."""

    def __init__(self, parsed_fields: dict | None) -> None:
        self.parsed_fields = parsed_fields
        self.requests: list[dict] = []
        self.responses = self

    def parse(self, **request):
        self.requests.append(request)
        if self.parsed_fields is None:
            return SimpleNamespace(output_parsed=None)
        return SimpleNamespace(output_parsed=request["text_format"](**self.parsed_fields))


def create_strategy(openai_client) -> OpenAIContextRelevanceJudgingStrategy:
    return OpenAIContextRelevanceJudgingStrategy(SETTINGS.evals.context_relevance, openai_client)


def test_openai_context_relevance_judging_strategy_judge_returns_the_positions_of_the_passage_ids():
    client = StubOpenAIClient(
        {
            "verdicts": [
                {"passage_id": "c3", "helps": False},
                {"passage_id": "c1", "helps": True},
                {"passage_id": "c3", "helps": True},
            ]
        }
    )
    assert create_strategy(client).judge(QUESTION, KEPT) == (
        ItemVerdict(2, False),
        ItemVerdict(0, True),
        ItemVerdict(2, True),
    )


def test_openai_context_relevance_judging_strategy_judge_passes_the_settings_and_the_passages():
    client = StubOpenAIClient({"verdicts": []})
    create_strategy(client).judge(QUESTION, KEPT[:2])
    [request] = client.requests
    assert request["model"] == "gpt-6.1-terra"
    assert request["reasoning"] == {"effort": "medium"}
    assert request["instructions"] == SETTINGS.evals.context_relevance.instructions
    assert request["input"] == (
        f"Question:\n{QUESTION}\n\n"
        "[c1] handbook/severance.md\nThe base is 4 weeks of pay, plus 2 weeks per completed year.\n\n"
        "[c2] handbook/managing-work-devices.md\nReturn the laptop within five business days."
    )


def test_openai_context_relevance_judging_strategy_judge_lists_the_passage_ids_as_the_enum_of_the_schema():
    client = StubOpenAIClient({"verdicts": []})
    create_strategy(client).judge(QUESTION, KEPT)
    schema = client.requests[0]["text_format"].model_json_schema()
    verdict_schema = next(iter(schema["$defs"].values()))
    assert verdict_schema["properties"]["passage_id"]["enum"] == ["c1", "c2", "c3"]


def test_openai_context_relevance_judging_strategy_judge_returns_none_for_a_refusal():
    assert create_strategy(StubOpenAIClient(None)).judge(QUESTION, KEPT) is None


def test_context_relevance_judging_strategy_factory_create_returns_the_openai_strategy():
    strategy = ContextRelevanceJudgingStrategyFactory.create(SETTINGS, StubOpenAIClient(None))
    assert isinstance(strategy, OpenAIContextRelevanceJudgingStrategy)


@pytest.mark.integration
def test_openai_context_relevance_judging_strategy_judge_returns_verdicts_from_openai():
    from openai import OpenAI as OpenAIClient

    load_secrets(SETTINGS.base_dir)
    with OpenAIClient() as client:
        verdicts = create_strategy(client).judge(QUESTION, KEPT[:2])
    assert {verdict.position for verdict in verdicts} <= {0, 1}
    assert verdicts
