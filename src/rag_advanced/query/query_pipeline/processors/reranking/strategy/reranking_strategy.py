"""RerankingStrategy, the interface of a reranking of candidates against a question."""

from abc import ABC, abstractmethod
from collections.abc import Sequence

from rag_advanced.db.collection_definition import FoundChunk


class RerankingStrategy(ABC):
    """Orders candidates by how well they answer a question."""

    @abstractmethod
    def rerank(self, question: str, candidates: Sequence[FoundChunk], top_k: int) -> tuple[str, ...]:
        """Return the chunk ids the model named, in its order, repeats included; () when it refused."""
