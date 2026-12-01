"""SubjectTaggingStrategy, the interface of the model call that picks a document's subjects."""

from abc import ABC, abstractmethod


class SubjectTaggingStrategy(ABC):
    """Asks a model which subjects of the vocabulary a document is about."""

    @abstractmethod
    def tag(self, document_text: str) -> tuple[str, ...]:
        """Return the subject names the model picked, as it gave them."""
