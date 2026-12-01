"""Tests of the OpenAI embedding strategy and its factory.

The ordinary tests use StubOpenAIClient and call no model. The test marked
integration calls the real OpenAI API and runs only on Yuri's word.
"""

from pathlib import Path
from types import SimpleNamespace

import pytest

from rag_advanced.ingest.ingest_pipeline.processors.embedding.strategy.embedding_strategy_factory import (
    EmbeddingStrategyFactory,
)
from rag_advanced.ingest.ingest_pipeline.processors.embedding.strategy.openai_embedding_strategy import (
    OpenAIEmbeddingStrategy,
)
from rag_advanced.settings import load_secrets, load_settings

REPOSITORY_ROOT = Path(__file__).parents[6]
SETTINGS = load_settings(REPOSITORY_ROOT)
DIMENSIONS = 3072  # text-embedding-3-large


class StubOpenAIClient:
    """Answers embeddings.create with the given vector and records the requests."""

    def __init__(self, vector: list[float]) -> None:
        self.vector = vector
        self.requests: list[dict] = []
        self.embeddings = self

    def create(self, **request):
        self.requests.append(request)
        return SimpleNamespace(data=[SimpleNamespace(embedding=self.vector)])


def test_openai_embedding_strategy_embed_returns_the_vector_of_the_text():
    client = StubOpenAIClient([0.25, 0.5, 0.75])
    assert OpenAIEmbeddingStrategy(SETTINGS.embedding, client).embed("Severance depends on tenure.") == (0.25, 0.5, 0.75)


def test_openai_embedding_strategy_embed_passes_the_model_and_the_text():
    client = StubOpenAIClient([0.25])
    OpenAIEmbeddingStrategy(SETTINGS.embedding, client).embed("Severance depends on tenure.")
    assert client.requests == [{"model": "text-embedding-3-large", "input": ["Severance depends on tenure."]}]


def test_embedding_strategy_factory_create_returns_the_openai_strategy():
    strategy = EmbeddingStrategyFactory.create(SETTINGS, StubOpenAIClient([0.25]))
    assert isinstance(strategy, OpenAIEmbeddingStrategy)


@pytest.mark.integration
def test_openai_embedding_strategy_embed_returns_a_vector_of_the_model_dimension_from_openai():
    from openai import OpenAI as OpenAIClient

    load_secrets(SETTINGS.base_dir)
    with OpenAIClient() as client:
        vector = OpenAIEmbeddingStrategy(SETTINGS.embedding, client).embed("Promotion cycles run twice per year.")
    assert len(vector) == DIMENSIONS
    assert all(isinstance(value, float) for value in vector)
