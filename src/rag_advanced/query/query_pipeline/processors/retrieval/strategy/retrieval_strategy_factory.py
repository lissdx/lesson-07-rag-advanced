"""RetrievalStrategyFactory, which creates the retrieval strategy that `search` of the run names."""

from rag_advanced.db.chunk_database import ChunkDatabase
from rag_advanced.query.query_pipeline.processors.retrieval.strategy.hybrid_retrieval_strategy import (
    HybridRetrievalStrategy,
)
from rag_advanced.query.query_pipeline.processors.retrieval.strategy.retrieval_strategy import RetrievalStrategy
from rag_advanced.query.query_pipeline.processors.retrieval.strategy.vector_retrieval_strategy import (
    VectorRetrievalStrategy,
)
from rag_advanced.settings import Settings


class RetrievalStrategyFactory:
    """Creates the vector or the hybrid strategy, as `search` of [query.defaults] names it."""

    @staticmethod
    def create(settings: Settings, chunk_database: ChunkDatabase) -> RetrievalStrategy:
        search = settings.query.defaults.search
        match search:
            case "vector":
                return VectorRetrievalStrategy(chunk_database)
            case "hybrid":
                return HybridRetrievalStrategy(chunk_database)
        raise ValueError(f"search {search!r} has no retrieval strategy")
