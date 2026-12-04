"""PlannedQuestionMessage, a request whose search queries have their vectors and their planned subjects."""

from dataclasses import dataclass

from yapypl import Message

from rag_advanced.db.collection_definition import FoundSubject
from rag_advanced.query.query_pipeline.shared.messages.question_message import RewritingReport
from rag_advanced.query.query_pipeline.shared.messages.request_metadata import RequestMetadata


@dataclass(frozen=True)
class PlannedSearchQuery:
    """A search query and the subjects of its subject filter with their similarities, or why it has none."""

    text: str
    subjects: tuple[FoundSubject, ...]  # the planned subjects, the most similar first; empty: no subject filter
    no_subjects_reason: str | None  # None when subjects are given


@dataclass(frozen=True)
class PlannedEmbeddedSearchQuery:
    """A planned search query and its query vector, which the retrieval searches with."""

    search_query: PlannedSearchQuery
    vector: tuple[float, ...]


@dataclass(frozen=True)
class PlannedQuestionMessage(Message):
    """A request whose search queries each have their vector and their planned subjects."""

    metadata: RequestMetadata
    rewriting: RewritingReport | None
    search_queries: tuple[PlannedEmbeddedSearchQuery, ...]
