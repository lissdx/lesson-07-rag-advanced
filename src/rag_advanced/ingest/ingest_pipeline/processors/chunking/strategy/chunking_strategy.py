"""ChunkingStrategy, the interface of the cutting of a document's text into chunks."""

from abc import ABC, abstractmethod


class ChunkingStrategy(ABC):
    """Cuts a document's text into the texts of its chunks."""

    @abstractmethod
    def chunk(self, document_text: str) -> list[str]:
        """Return the texts of the chunks, in their order."""
