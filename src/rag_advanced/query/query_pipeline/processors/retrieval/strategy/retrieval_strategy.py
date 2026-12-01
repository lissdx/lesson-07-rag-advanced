"""RetrievalStrategy, the interface of a search of the chunk collection for one search query."""

from abc import ABC, abstractmethod
from collections.abc import Sequence

from rag_advanced.db.chunk_database import ChunkFilter
from rag_advanced.db.collection_definition import FoundChunk


class RetrievalStrategy(ABC):
    """Finds the candidates of one search query."""

    @abstractmethod
    def retrieve(self, text: str, vector: Sequence[float], chunk_filter: ChunkFilter, limit: int) -> list[FoundChunk]:
        """Return up to `limit` chunks that `chunk_filter` lets through, the best first, ranked from 1."""
