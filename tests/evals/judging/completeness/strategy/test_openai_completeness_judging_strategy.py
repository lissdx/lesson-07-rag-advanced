"""Tests of the OpenAI completeness judging strategy and its factory.

The ordinary tests use StubOpenAIClient and call no model. The test marked
integration calls the real OpenAI API and runs only on Yuri's word.
"""

from pathlib import Path
from types import SimpleNamespace

import pytest

from evals.judging.completeness.strategy.completeness_judging_strategy_factory import (
    CompletenessJudgingStrategyFactory,
)
from evals.judging.completeness.strategy.openai_completeness_judging_strategy import (
    OpenAICompletenessJudgingStrategy,
)
from evals.judging.verdicts import ItemVerdict
from rag_advanced.settings import load_secrets, load_settings

REPOSITORY_ROOT = Path(__file__).parents[5]
SETTINGS = load_settings(REPOSITORY_ROOT)
QUESTION = "How much severance do I get after 3 years?"
ANSWER = "You get 4 weeks of pay plus 2 weeks per completed year [handbook/severance.md]."
KEY_FACTS = ("The base is 4 weeks of pay", "Severance is capped at 16 weeks")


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


def create_strategy(openai_client) -> OpenAICompletenessJudgingStrategy:
    return OpenAICompletenessJudgingStrategy(SETTINGS.evals.completeness, openai_client)


def test_openai_completeness_judging_strategy_judge_returns_the_positions_of_the_fact_ids():
    client = StubOpenAIClient({"verdicts": [{"fact_id": "f2", "stated": False}, {"fact_id": "f1", "stated": True}]})
    assert create_strategy(client).judge(QUESTION, ANSWER, KEY_FACTS) == (ItemVerdict(1, False), ItemVerdict(0, True))


def test_openai_completeness_judging_strategy_judge_passes_the_settings_the_answer_and_the_facts():
    client = StubOpenAIClient({"verdicts": []})
    create_strategy(client).judge(QUESTION, ANSWER, KEY_FACTS)
    [request] = client.requests
    assert request["model"] == "gpt-6.1-terra"
    assert request["reasoning"] == {"effort": "medium"}
    assert request["instructions"] == SETTINGS.evals.completeness.instructions
    assert request["input"] == (
        f"Question:\n{QUESTION}\n\n"
        f"Answer:\n{ANSWER}\n\n"
        "Key facts:\n[f1] The base is 4 weeks of pay\n[f2] Severance is capped at 16 weeks"
    )


def test_openai_completeness_judging_strategy_judge_lists_the_fact_ids_as_the_enum_of_the_schema():
    client = StubOpenAIClient({"verdicts": []})
    create_strategy(client).judge(QUESTION, ANSWER, KEY_FACTS)
    schema = client.requests[0]["text_format"].model_json_schema()
    verdict_schema = next(iter(schema["$defs"].values()))
    assert verdict_schema["properties"]["fact_id"]["enum"] == ["f1", "f2"]


def test_openai_completeness_judging_strategy_judge_returns_none_for_a_refusal():
    assert create_strategy(StubOpenAIClient(None)).judge(QUESTION, ANSWER, KEY_FACTS) is None


def test_completeness_judging_strategy_factory_create_returns_the_openai_strategy():
    strategy = CompletenessJudgingStrategyFactory.create(SETTINGS, StubOpenAIClient(None))
    assert isinstance(strategy, OpenAICompletenessJudgingStrategy)


@pytest.mark.integration
def test_openai_completeness_judging_strategy_judge_returns_verdicts_from_openai():
    from openai import OpenAI as OpenAIClient

    load_secrets(SETTINGS.base_dir)
    with OpenAIClient() as client:
        verdicts = create_strategy(client).judge(QUESTION, ANSWER, KEY_FACTS)
    assert {verdict.position for verdict in verdicts} <= {0, 1}
    assert verdicts
