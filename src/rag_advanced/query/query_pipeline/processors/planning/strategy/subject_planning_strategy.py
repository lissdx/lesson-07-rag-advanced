"""SubjectPlanningStrategy, the interface of a subject planning."""

from abc import ABC, abstractmethod


class SubjectPlanningStrategy(ABC):
    """Picks the subjects of a search query from the subject vocabulary."""

    @abstractmethod
    def plan(self, search_query: str, max_subjects: int) -> tuple[str, ...]:
        """Return the subject names as the model gave them; () when it refused."""
