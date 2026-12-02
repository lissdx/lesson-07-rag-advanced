"""CompletenessJudgingStrategy, the model call of the completeness judge."""

from abc import ABC, abstractmethod
from collections.abc import Sequence

from evals.judging.verdicts import ItemVerdict


class CompletenessJudgingStrategy(ABC):
    @abstractmethod
    def judge(self, question: str, answer: str, key_facts: Sequence[str]) -> tuple[ItemVerdict, ...] | None:
        """Return per key fact, by its position, whether the answer states it; None when the model refused."""
