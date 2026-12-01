"""QueryEmbeddingStrategy, the interface of a query embedding."""

from abc import ABC, abstractmethod


class QueryEmbeddingStrategy(ABC):
    """Computes the vector of a search query."""

    @abstractmethod
    def embed(self, text: str) -> tuple[float, ...]:
        """Return the vector of `text`."""
