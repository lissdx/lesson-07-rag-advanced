"""Tests of the OpenAI subject planning strategy and its factory.

The ordinary tests use StubOpenAIClient and call no model. The test marked
integration calls the real OpenAI API and runs only on Yuri's word.
"""

from pathlib import Path
from types import SimpleNamespace

import pytest

from rag_advanced.query.query_pipeline.processors.planning.strategy.openai_subject_planning_strategy import (
    OpenAISubjectPlanningStrategy,
)
from rag_advanced.query.query_pipeline.processors.planning.strategy.subject_planning_strategy_factory import (
    SubjectPlanningStrategyFactory,
)
from rag_advanced.settings import load_secrets, load_settings

REPOSITORY_ROOT = Path(__file__).parents[6]
SETTINGS = load_settings(REPOSITORY_ROOT)
SEARCH_QUERY = "How do promotions work?"


class StubOpenAIClient:
    """Answers responses.parse with the given subjects, None for a refusal, and records the requests."""

    def __init__(self, subjects: list[str] | None) -> None:
        self.subjects = subjects
        self.requests: list[dict] = []
        self.responses = self

    def parse(self, **request):
        self.requests.append(request)
        if self.subjects is None:
            return SimpleNamespace(output_parsed=None)
        return SimpleNamespace(output_parsed=request["text_format"](subjects=self.subjects))


def create_strategy(openai_client) -> OpenAISubjectPlanningStrategy:
    return OpenAISubjectPlanningStrategy(SETTINGS.query.planning, SETTINGS.subjects.names, openai_client)


def test_openai_subject_planning_strategy_plan_returns_the_parsed_subjects():
    client = StubOpenAIClient(["careers_titles_and_promotions", "performance_and_feedback"])
    assert create_strategy(client).plan(SEARCH_QUERY, 9) == ("careers_titles_and_promotions", "performance_and_feedback")


def test_openai_subject_planning_strategy_plan_passes_the_settings_the_vocabulary_the_limit_and_the_search_query():
    client = StubOpenAIClient(["careers_titles_and_promotions"])
    create_strategy(client).plan(SEARCH_QUERY, 2)
    [request] = client.requests
    assert request["model"] == "gpt-6-luna"
    assert request["reasoning"] == {"effort": "low"}
    assert request["instructions"] == SETTINGS.query.planning.instructions
    names = "\n".join(SETTINGS.subjects.names)
    assert request["input"] == f"Subjects:\n{names}\n\nPick at most 2.\n\nSearch query:\n{SEARCH_QUERY}"


def test_openai_subject_planning_strategy_plan_passes_the_vocabulary_as_the_enum_of_the_schema():
    client = StubOpenAIClient(["careers_titles_and_promotions"])
    create_strategy(client).plan(SEARCH_QUERY, 9)
    schema = client.requests[0]["text_format"].model_json_schema()
    assert schema["properties"]["subjects"]["items"]["enum"] == list(SETTINGS.subjects.names)


def test_openai_subject_planning_strategy_plan_returns_nothing_for_a_refusal():
    assert create_strategy(StubOpenAIClient(None)).plan(SEARCH_QUERY, 9) == ()


def test_subject_planning_strategy_factory_create_returns_the_openai_strategy():
    strategy = SubjectPlanningStrategyFactory.create(SETTINGS, StubOpenAIClient([]))
    assert isinstance(strategy, OpenAISubjectPlanningStrategy)


@pytest.mark.integration
def test_openai_subject_planning_strategy_plan_returns_names_of_the_vocabulary_from_openai():
    from openai import OpenAI as OpenAIClient

    load_secrets(SETTINGS.base_dir)
    with OpenAIClient() as client:
        subjects = create_strategy(client).plan(SEARCH_QUERY, len(SETTINGS.subjects.names))
    assert set(subjects) <= set(SETTINGS.subjects.names)
