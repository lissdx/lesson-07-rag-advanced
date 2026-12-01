"""Tests of the listwise reranking strategy and its factory.

The ordinary tests use StubOpenAIClient and call no model. The test marked
integration calls the real OpenAI API and runs only on Yuri's word.
"""

from datetime import date
from pathlib import Path
from types import SimpleNamespace

import pytest

from rag_advanced.db.collection_definition import Audience, FoundChunk
from rag_advanced.query.query_pipeline.processors.reranking.strategy.listwise_reranking_strategy import (
    ListwiseRerankingStrategy,
)
from rag_advanced.query.query_pipeline.processors.reranking.strategy.reranking_strategy_factory import (
    RerankingStrategyFactory,
)
from rag_advanced.settings import load_secrets, load_settings

REPOSITORY_ROOT = Path(__file__).parents[6]
SETTINGS = load_settings(REPOSITORY_ROOT)
QUESTION = "How do promotions work?"


def found(chunk_id: str, source: str, text: str) -> FoundChunk:
    return FoundChunk(
        chunk_id=chunk_id,
        rank=1,
        text=text,
        source=source,
        corpus=source.split("/")[0],
        audience=Audience.ALL,
        last_updated=date(2025, 4, 13),
        subjects=(),
    )


CANDIDATES = (
    found("uuid-a", "handbook/making-a-career.md", "Promotion cycles run twice per year."),
    found("uuid-b", "handbook/severance.md", "Severance depends on tenure."),
    found("uuid-c", "handbook/titles-for-QA.md", "A QA engineer moves from O3 to O4 with evidence."),
)


class StubOpenAIClient:
    """Answers responses.parse with the given passage ids, None for a refusal, and records the requests."""

    def __init__(self, passage_ids: list[str] | None) -> None:
        self.passage_ids = passage_ids
        self.requests: list[dict] = []
        self.responses = self

    def parse(self, **request):
        self.requests.append(request)
        if self.passage_ids is None:
            return SimpleNamespace(output_parsed=None)
        return SimpleNamespace(output_parsed=request["text_format"](passage_ids=self.passage_ids))


def create_strategy(openai_client) -> ListwiseRerankingStrategy:
    return ListwiseRerankingStrategy(SETTINGS.query.reranking, openai_client)


def test_listwise_reranking_strategy_rerank_returns_the_chunk_ids_of_the_passage_ids_repeats_kept():
    client = StubOpenAIClient(["p3", "p1", "p3"])
    assert create_strategy(client).rerank(QUESTION, CANDIDATES, 3) == ("uuid-c", "uuid-a", "uuid-c")


def test_listwise_reranking_strategy_rerank_passes_the_settings_and_the_passages():
    client = StubOpenAIClient(["p1"])
    create_strategy(client).rerank(QUESTION, CANDIDATES, 2)
    [request] = client.requests
    assert request["model"] == "gpt-6-luna"
    assert request["reasoning"] == {"effort": "medium"}
    assert request["instructions"] == SETTINGS.query.reranking.instructions
    assert request["input"] == (
        f"Question:\n{QUESTION}\n\n"
        "[p1] handbook/making-a-career.md\nPromotion cycles run twice per year.\n\n"
        "[p2] handbook/severance.md\nSeverance depends on tenure.\n\n"
        "[p3] handbook/titles-for-QA.md\nA QA engineer moves from O3 to O4 with evidence.\n\n"
        "Return the ids of at most 2 passages."
    )


def test_listwise_reranking_strategy_rerank_lists_the_passage_ids_as_the_enum_of_the_schema():
    client = StubOpenAIClient(["p1"])
    create_strategy(client).rerank(QUESTION, CANDIDATES, 3)
    schema = client.requests[0]["text_format"].model_json_schema()
    assert schema["properties"]["passage_ids"]["items"]["enum"] == ["p1", "p2", "p3"]


def test_listwise_reranking_strategy_rerank_builds_the_enum_for_each_call():
    client = StubOpenAIClient(["p1"])
    strategy = create_strategy(client)
    strategy.rerank(QUESTION, CANDIDATES[:1], 3)
    strategy.rerank(QUESTION, CANDIDATES, 3)
    enums = [request["text_format"].model_json_schema()["properties"]["passage_ids"]["items"] for request in client.requests]
    assert [item.get("enum", [item.get("const")]) for item in enums] == [["p1"], ["p1", "p2", "p3"]]


def test_listwise_reranking_strategy_rerank_returns_nothing_for_a_refusal():
    assert create_strategy(StubOpenAIClient(None)).rerank(QUESTION, CANDIDATES, 3) == ()


def test_reranking_strategy_factory_create_returns_the_listwise_strategy():
    assert isinstance(RerankingStrategyFactory.create(SETTINGS, StubOpenAIClient([])), ListwiseRerankingStrategy)


@pytest.mark.integration
def test_listwise_reranking_strategy_rerank_returns_ids_of_the_candidates_from_openai():
    from openai import OpenAI as OpenAIClient

    candidates = (
        *CANDIDATES,
        found("uuid-d", "handbook/benefits-and-perks.md", "Vacation rolls over, capped at 27 days."),
        found("uuid-e", "handbook/moonlighting.md", "You cannot work part-time for a competitor."),
    )
    load_secrets(SETTINGS.base_dir)
    with OpenAIClient() as client:
        chunk_ids = create_strategy(client).rerank(QUESTION, candidates, 3)
    assert set(chunk_ids) <= {chunk.chunk_id for chunk in candidates}
