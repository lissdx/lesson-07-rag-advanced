"""QueryRewritingStrategy, the interface of a query rewriting."""

from abc import ABC, abstractmethod


class QueryRewritingStrategy(ABC):
    """Turns a question into search queries."""

    @abstractmethod
    def rewrite(self, question: str, max_queries: int) -> tuple[str, ...]:
        """Return the search queries as the model gave them; () when it refused."""
