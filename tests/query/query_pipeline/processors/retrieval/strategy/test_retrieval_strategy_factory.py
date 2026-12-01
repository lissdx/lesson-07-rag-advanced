"""Tests of RetrievalStrategyFactory."""

from pathlib import Path

import pytest

from rag_advanced.query.query_pipeline.processors.retrieval.strategy.hybrid_retrieval_strategy import (
    HybridRetrievalStrategy,
)
from rag_advanced.query.query_pipeline.processors.retrieval.strategy.retrieval_strategy_factory import (
    RetrievalStrategyFactory,
)
from rag_advanced.query.query_pipeline.processors.retrieval.strategy.vector_retrieval_strategy import (
    VectorRetrievalStrategy,
)
from rag_advanced.settings import apply_parameters, load_settings

REPOSITORY_ROOT = Path(__file__).parents[6]


@pytest.mark.parametrize(
    ("search", "strategy_class"),
    [("vector", VectorRetrievalStrategy), ("hybrid", HybridRetrievalStrategy)],
)
def test_retrieval_strategy_factory_create_returns_the_strategy_of_the_search(search, strategy_class):
    settings = apply_parameters(load_settings(REPOSITORY_ROOT), "query", {"search": search})
    assert isinstance(RetrievalStrategyFactory.create(settings, chunk_database=object()), strategy_class)
