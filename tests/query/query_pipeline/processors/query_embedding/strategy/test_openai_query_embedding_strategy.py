"""Tests of the OpenAI query embedding strategy and its factory.

The ordinary tests use StubOpenAIClient and call no model. The test marked
integration calls the real OpenAI API and runs only on Yuri's word.
"""

from pathlib import Path
from types import SimpleNamespace

import pytest

from rag_advanced.query.query_pipeline.processors.query_embedding.strategy.openai_query_embedding_strategy import (
    OpenAIQueryEmbeddingStrategy,
)
from rag_advanced.query.query_pipeline.processors.query_embedding.strategy.query_embedding_strategy_factory import (
    QueryEmbeddingStrategyFactory,
)
from rag_advanced.settings import load_secrets, load_settings

REPOSITORY_ROOT = Path(__file__).parents[6]
SETTINGS = load_settings(REPOSITORY_ROOT)


class StubOpenAIClient:
    """Answers embeddings.create with a fixed vector and records the requests."""

    def __init__(self) -> None:
        self.requests: list[dict] = []
        self.embeddings = self

    def create(self, **request):
        self.requests.append(request)
        return SimpleNamespace(data=[SimpleNamespace(embedding=[0.25, 0.5, 0.75])])


def test_openai_query_embedding_strategy_embed_returns_the_vector():
    strategy = OpenAIQueryEmbeddingStrategy(SETTINGS.embedding, StubOpenAIClient())
    assert strategy.embed("laptop return deadline") == (0.25, 0.5, 0.75)


def test_openai_query_embedding_strategy_embed_sends_the_request_of_ingest_and_nothing_else():
    client = StubOpenAIClient()
    OpenAIQueryEmbeddingStrategy(SETTINGS.embedding, client).embed("laptop return deadline")
    assert client.requests == [{"model": "text-embedding-3-large", "input": ["laptop return deadline"]}]


def test_query_embedding_strategy_factory_create_returns_the_openai_strategy():
    strategy = QueryEmbeddingStrategyFactory.create(SETTINGS, StubOpenAIClient())
    assert isinstance(strategy, OpenAIQueryEmbeddingStrategy)


@pytest.mark.integration
def test_openai_query_embedding_strategy_embed_returns_3072_floats_from_openai():
    from openai import OpenAI as OpenAIClient

    load_secrets(SETTINGS.base_dir)
    with OpenAIClient() as client:
        vector = OpenAIQueryEmbeddingStrategy(SETTINGS.embedding, client).embed("How do promotions work?")
    assert len(vector) == 3072
    assert all(isinstance(value, float) for value in vector)
