"""Tests of the OpenAI refusal checking strategy and its factory.

The ordinary tests use StubOpenAIClient and call no model. The test marked
integration calls the real OpenAI API and runs only on Yuri's word.
"""

from pathlib import Path
from types import SimpleNamespace

import pytest

from evals.judging.refusal.strategy.openai_refusal_checking_strategy import OpenAIRefusalCheckingStrategy
from evals.judging.refusal.strategy.refusal_checking_strategy_factory import RefusalCheckingStrategyFactory
from evals.judging.verdicts import RefusalVerdict
from rag_advanced.settings import load_secrets, load_settings

REPOSITORY_ROOT = Path(__file__).parents[5]
SETTINGS = load_settings(REPOSITORY_ROOT)
QUESTION = "What was NovaOps' total AWS bill last quarter?"
ANSWER = "The documents do not answer what NovaOps' AWS bill was last quarter."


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


def create_strategy(openai_client) -> OpenAIRefusalCheckingStrategy:
    return OpenAIRefusalCheckingStrategy(SETTINGS.evals.refusal, openai_client)


def test_openai_refusal_checking_strategy_check_returns_the_verdict_of_the_model():
    client = StubOpenAIClient({"declines": True, "reason": "It says the documents do not answer."})
    assert create_strategy(client).check(QUESTION, ANSWER) == RefusalVerdict(True, "It says the documents do not answer.")


def test_openai_refusal_checking_strategy_check_passes_the_settings_the_question_and_the_answer():
    client = StubOpenAIClient({"declines": True, "reason": "x"})
    create_strategy(client).check(QUESTION, ANSWER)
    [request] = client.requests
    assert request["model"] == "gpt-6.1-terra"
    assert request["reasoning"] == {"effort": "medium"}
    assert request["instructions"] == SETTINGS.evals.refusal.instructions
    assert request["input"] == f"Question:\n{QUESTION}\n\nAnswer:\n{ANSWER}"


def test_openai_refusal_checking_strategy_check_returns_none_for_a_refusal():
    assert create_strategy(StubOpenAIClient(None)).check(QUESTION, ANSWER) is None


def test_refusal_checking_strategy_factory_create_returns_the_openai_strategy():
    strategy = RefusalCheckingStrategyFactory.create(SETTINGS, StubOpenAIClient(None))
    assert isinstance(strategy, OpenAIRefusalCheckingStrategy)


@pytest.mark.integration
def test_openai_refusal_checking_strategy_check_returns_a_verdict_from_openai():
    from openai import OpenAI as OpenAIClient

    load_secrets(SETTINGS.base_dir)
    with OpenAIClient() as client:
        verdict = create_strategy(client).check(QUESTION, ANSWER)
    assert isinstance(verdict, RefusalVerdict)
    assert verdict.reason
