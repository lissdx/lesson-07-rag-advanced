"""AnsweringStrategy, the interface of an answer written from the kept chunks."""

from abc import ABC, abstractmethod
from collections.abc import Sequence

from rag_advanced.db.collection_definition import FoundChunk


class AnsweringStrategy(ABC):
    """Answers a question from the given chunks only."""

    @abstractmethod
    def answer(self, question: str, kept_chunks: Sequence[FoundChunk]) -> str:
        """Return the text of the answer."""
