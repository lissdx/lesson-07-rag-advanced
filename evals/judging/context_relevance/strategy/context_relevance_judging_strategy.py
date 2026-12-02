"""ContextRelevanceJudgingStrategy, the model call of the context relevance judge."""

from abc import ABC, abstractmethod
from collections.abc import Sequence

from evals.judging.verdicts import ItemVerdict
from rag_advanced.db.collection_definition import FoundChunk


class ContextRelevanceJudgingStrategy(ABC):
    @abstractmethod
    def judge(self, question: str, kept_chunks: Sequence[FoundChunk]) -> tuple[ItemVerdict, ...] | None:
        """Return per kept chunk, by its position, whether it helps answer the question; None when the model refused."""
