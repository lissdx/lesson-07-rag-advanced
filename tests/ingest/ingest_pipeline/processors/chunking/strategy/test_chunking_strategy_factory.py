"""Tests of the factory of the chunking strategies."""

from pathlib import Path

import pytest

from rag_advanced.ingest.ingest_pipeline.processors.chunking.strategy.chunking_strategy_factory import (
    ChunkingStrategyFactory,
)
from rag_advanced.ingest.ingest_pipeline.processors.chunking.strategy.fixed_size_chunking_strategy import (
    FixedSizeChunkingStrategy,
)
from rag_advanced.ingest.ingest_pipeline.processors.chunking.strategy.sentence_packing_chunking_strategy import (
    SentencePackingChunkingStrategy,
)
from rag_advanced.settings import IngestChunking, apply_parameters, load_settings

REPOSITORY_ROOT = Path(__file__).parents[6]
SETTINGS = load_settings(REPOSITORY_ROOT)


@pytest.mark.parametrize(
    ("strategy_name", "strategy_class"),
    [("fixed_size", FixedSizeChunkingStrategy), ("sentence_packing", SentencePackingChunkingStrategy)],
)
def test_chunking_strategy_factory_create_returns_the_strategy_named_by_the_settings(strategy_name, strategy_class):
    settings = apply_parameters(SETTINGS, "ingest", {"strategy": strategy_name})
    assert isinstance(ChunkingStrategyFactory.create(settings), strategy_class)


@pytest.mark.parametrize("strategy_name", list(IngestChunking.model_fields))
def test_chunking_strategy_factory_create_returns_a_strategy_for_every_option_of_the_settings(strategy_name):
    # A new [ingest.chunking.<option>] table without a strategy fails here.
    settings = apply_parameters(SETTINGS, "ingest", {"strategy": strategy_name})
    assert ChunkingStrategyFactory.create(settings) is not None
