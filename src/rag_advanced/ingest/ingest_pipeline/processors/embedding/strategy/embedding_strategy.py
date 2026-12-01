"""EmbeddingStrategy, the interface of the model call that computes a text's vector."""

from abc import ABC, abstractmethod


class EmbeddingStrategy(ABC):
    """Computes the vector of a text."""

    @abstractmethod
    def embed(self, text: str) -> tuple[float, ...]:
        """Return the vector of `text`, of the model's own dimension."""
