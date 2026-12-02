"""RefusalCheckingStrategy, the model call of the refusal check."""

from abc import ABC, abstractmethod

from evals.judging.verdicts import RefusalVerdict


class RefusalCheckingStrategy(ABC):
    @abstractmethod
    def check(self, question: str, answer: str) -> RefusalVerdict | None:
        """Return whether the answer declines to answer, and why; None when the model refused."""
