"""FaithfulnessJudgingStrategy, the model call of the faithfulness judge."""

from abc import ABC, abstractmethod
from collections.abc import Sequence

from evals.judging.verdicts import ClaimVerdict
from rag_advanced.db.collection_definition import FoundChunk


class FaithfulnessJudgingStrategy(ABC):
    @abstractmethod
    def judge(self, answer: str, kept_chunks: Sequence[FoundChunk]) -> tuple[ClaimVerdict, ...] | None:
        """Return each claim of the answer and whether the kept chunks support it; None when the model refused."""
