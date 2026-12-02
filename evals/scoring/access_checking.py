"""The access check: every candidate and every kept chunk must be readable by the question's access level."""

from dataclasses import dataclass

from rag_advanced.query.query_pipeline.shared.messages.cited_answer_message import CitedAnswerMessage


@dataclass(frozen=True)
class Leak:
    """A chunk whose audience is not one of the groups of the access level that asked."""

    source: str
    audience: str
    place: str  # "candidate" or "kept"


def find_leaks(cited_answer: CitedAnswerMessage) -> tuple[Leak, ...]:
    """Return every candidate of every search query, then every kept chunk, whose audience is not one of the groups."""
    groups = set(cited_answer.metadata.groups)
    candidates = (chunk for retrieved in cited_answer.search_queries for chunk in retrieved.candidates)
    leaks = [Leak(chunk.source, chunk.audience.value, "candidate") for chunk in candidates if chunk.audience not in groups]
    leaks.extend(
        Leak(chunk.source, chunk.audience.value, "kept")
        for chunk in cited_answer.reranking.kept
        if chunk.audience not in groups
    )
    return tuple(leaks)
