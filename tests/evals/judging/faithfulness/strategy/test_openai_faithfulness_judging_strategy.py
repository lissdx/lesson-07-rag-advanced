"""Tests of the OpenAI faithfulness judging strategy and its factory.

The ordinary tests use StubOpenAIClient and call no model. The test marked
integration calls the real OpenAI API and runs only on Yuri's word.
"""

from datetime import date
from pathlib import Path
from types import SimpleNamespace

import pytest

from evals.judging.faithfulness.strategy.faithfulness_judging_strategy_factory import (
    FaithfulnessJudgingStrategyFactory,
)
from evals.judging.faithfulness.strategy.openai_faithfulness_judging_strategy import (
    OpenAIFaithfulnessJudgingStrategy,
)
from evals.judging.verdicts import ClaimVerdict
from rag_advanced.db.collection_definition import Audience, FoundChunk
from rag_advanced.settings import load_secrets, load_settings

REPOSITORY_ROOT = Path(__file__).parents[5]
SETTINGS = load_settings(REPOSITORY_ROOT)
ANSWER = "Severance starts at 4 weeks of pay [handbook/severance.md]. It is paid in gold [handbook/severance.md]."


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


def create_strategy(openai_client) -> OpenAIFaithfulnessJudgingStrategy:
    return OpenAIFaithfulnessJudgingStrategy(SETTINGS.evals.faithfulness, openai_client)


def test_openai_faithfulness_judging_strategy_judge_returns_the_claims_of_the_model():
    client = StubOpenAIClient(
        {"claims": [{"claim": "Severance starts at 4 weeks.", "supported": True}, {"claim": "Gold.", "supported": False}]}
    )
    assert create_strategy(client).judge(ANSWER, KEPT) == (
        ClaimVerdict("Severance starts at 4 weeks.", True),
        ClaimVerdict("Gold.", False),
    )


def test_openai_faithfulness_judging_strategy_judge_passes_the_settings_and_the_documents():
    client = StubOpenAIClient({"claims": []})
    create_strategy(client).judge(ANSWER, KEPT)
    [request] = client.requests
    assert request["model"] == "gpt-6.1-terra"
    assert request["reasoning"] == {"effort": "medium"}
    assert request["instructions"] == SETTINGS.evals.faithfulness.instructions
    assert request["input"] == (
        "Document: handbook/severance.md\nThe base is 4 weeks of pay, plus 2 weeks per completed year.\n\n"
        "Document: handbook/managing-work-devices.md\nReturn the laptop within five business days.\n\n"
        f"Answer:\n{ANSWER}"
    )


def test_openai_faithfulness_judging_strategy_judge_says_so_when_there_is_no_document():
    client = StubOpenAIClient({"claims": []})
    create_strategy(client).judge("The documents do not answer it.", ())
    assert client.requests[0]["input"] == "Documents: none\n\nAnswer:\nThe documents do not answer it."


def test_openai_faithfulness_judging_strategy_judge_returns_none_for_a_refusal():
    assert create_strategy(StubOpenAIClient(None)).judge(ANSWER, KEPT) is None


def test_faithfulness_judging_strategy_factory_create_returns_the_openai_strategy():
    strategy = FaithfulnessJudgingStrategyFactory.create(SETTINGS, StubOpenAIClient(None))
    assert isinstance(strategy, OpenAIFaithfulnessJudgingStrategy)


@pytest.mark.integration
def test_openai_faithfulness_judging_strategy_judge_returns_claims_from_openai():
    from openai import OpenAI as OpenAIClient

    load_secrets(SETTINGS.base_dir)
    with OpenAIClient() as client:
        verdicts = create_strategy(client).judge(ANSWER, KEPT)
    assert verdicts
    assert all(isinstance(verdict, ClaimVerdict) for verdict in verdicts)
