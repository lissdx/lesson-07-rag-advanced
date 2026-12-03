"""SubjectEntry, one subject as the subject file gives it."""

from dataclasses import dataclass


@dataclass(frozen=True)
class SubjectEntry:
    """A subject's name and short description, as the subject file gives them."""

    name: str
    description: str
