"""Tests of the OpenAI query rewriting strategy and its factory.

The ordinary tests use StubOpenAIClient and call no model. The test marked
integration calls the real OpenAI API and runs only on Yuri's word.
"""

from pathlib import Path
from types import SimpleNamespace

import pytest

from rag_advanced.query.query_pipeline.processors.rewriting.strategy.openai_query_rewriting_strategy import (
    OpenAIQueryRewritingStrategy,
)
from rag_advanced.query.query_pipeline.processors.rewriting.strategy.query_rewriting_strategy_factory import (
    QueryRewritingStrategyFactory,
)
from rag_advanced.settings import load_secrets, load_settings

REPOSITORY_ROOT = Path(__file__).parents[6]
SETTINGS = load_settings(REPOSITORY_ROOT)
QUESTION = (
    "Can I take a part-time job at another software company, "
    "and how long do I have to return my laptop when I leave?"
)


class StubOpenAIClient:
    """Answers responses.parse with the given search queries, None for a refusal, and records the requests."""

    def __init__(self, search_queries: list[str] | None) -> None:
        self.search_queries = search_queries
        self.requests: list[dict] = []
        self.responses = self

    def parse(self, **request):
        self.requests.append(request)
        if self.search_queries is None:
            return SimpleNamespace(output_parsed=None)
        return SimpleNamespace(output_parsed=request["text_format"](search_queries=self.search_queries))


def create_strategy(openai_client) -> OpenAIQueryRewritingStrategy:
    return OpenAIQueryRewritingStrategy(SETTINGS.query.rewriting, openai_client)


def test_openai_query_rewriting_strategy_rewrite_returns_the_parsed_search_queries():
    client = StubOpenAIClient(["part-time job at a software company", "laptop return deadline"])
    assert create_strategy(client).rewrite(QUESTION, 5) == ("part-time job at a software company", "laptop return deadline")


def test_openai_query_rewriting_strategy_rewrite_passes_the_settings_the_limit_and_the_question():
    client = StubOpenAIClient(["laptop return deadline"])
    create_strategy(client).rewrite(QUESTION, 3)
    [request] = client.requests
    assert request["model"] == "gpt-6-luna"
    assert request["reasoning"] == {"effort": "low"}
    assert request["instructions"] == SETTINGS.query.rewriting.instructions
    assert request["input"] == f"Return at most 3 search queries.\n\nQuestion:\n{QUESTION}"


def test_openai_query_rewriting_strategy_rewrite_asks_for_a_list_of_search_queries():
    client = StubOpenAIClient(["laptop return deadline"])
    create_strategy(client).rewrite(QUESTION, 5)
    schema = client.requests[0]["text_format"].model_json_schema()
    assert schema["properties"]["search_queries"]["items"]["type"] == "string"


def test_openai_query_rewriting_strategy_rewrite_returns_nothing_for_a_refusal():
    assert create_strategy(StubOpenAIClient(None)).rewrite(QUESTION, 5) == ()


def test_query_rewriting_strategy_factory_create_returns_the_openai_strategy():
    strategy = QueryRewritingStrategyFactory.create(SETTINGS, StubOpenAIClient(["laptop"]))
    assert isinstance(strategy, OpenAIQueryRewritingStrategy)


@pytest.mark.integration
def test_openai_query_rewriting_strategy_rewrite_returns_search_queries_from_openai():
    from openai import OpenAI as OpenAIClient

    load_secrets(SETTINGS.base_dir)
    with OpenAIClient() as client:
        search_queries = create_strategy(client).rewrite(QUESTION, SETTINGS.query.defaults.rewriting_max_queries)
    assert len(search_queries) >= 1
