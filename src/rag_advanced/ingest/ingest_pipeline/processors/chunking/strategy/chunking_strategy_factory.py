"""ChunkingStrategyFactory, which creates the chunking strategy that the settings name."""

from rag_advanced.ingest.ingest_pipeline.processors.chunking.strategy.chunking_strategy import ChunkingStrategy
from rag_advanced.ingest.ingest_pipeline.processors.chunking.strategy.fixed_size_chunking_strategy import (
    FixedSizeChunkingStrategy,
)
from rag_advanced.ingest.ingest_pipeline.processors.chunking.strategy.sentence_packing_chunking_strategy import (
    SentencePackingChunkingStrategy,
)
from rag_advanced.settings import Settings


class ChunkingStrategyFactory:
    """Creates the strategy named by `strategy` of [ingest.defaults], with the table of that option."""

    @staticmethod
    def create(settings: Settings) -> ChunkingStrategy:
        chunking = settings.ingest.chunking
        # The settings module has already checked that the name is an option of [ingest.chunking.*].
        match settings.ingest.defaults.strategy:
            case "fixed_size":
                return FixedSizeChunkingStrategy(chunking.fixed_size)
            case "sentence_packing":
                return SentencePackingChunkingStrategy(chunking.sentence_packing)
            case strategy_name:
                raise ValueError(f"chunking strategy {strategy_name!r} has no implementation")
