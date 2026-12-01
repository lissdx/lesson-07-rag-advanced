"""VectorRetrievalStrategy, the search by the search query's vector alone."""

from collections.abc import Sequence

from rag_advanced.db.chunk_database import ChunkDatabase, ChunkFilter
from rag_advanced.db.collection_definition import FoundChunk
from rag_advanced.query.query_pipeline.processors.retrieval.strategy.retrieval_strategy import RetrievalStrategy


class VectorRetrievalStrategy(RetrievalStrategy):
    """One vector search of the chunk collection."""

    def __init__(self, chunk_database: ChunkDatabase) -> None:
        self._chunk_database = chunk_database

    def retrieve(self, text: str, vector: Sequence[float], chunk_filter: ChunkFilter, limit: int) -> list[FoundChunk]:
        return self._chunk_database.search_by_vector(vector, chunk_filter, limit)
