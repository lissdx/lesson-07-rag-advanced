"""EmbeddedQuestionMessage, a request whose search queries have their vectors."""

from dataclasses import dataclass

from yapypl import Message

from rag_advanced.query.query_pipeline.shared.messages.planned_question_message import PlannedSearchQuery
from rag_advanced.query.query_pipeline.shared.messages.question_message import RewritingReport
from rag_advanced.query.query_pipeline.shared.messages.request_metadata import RequestMetadata


@dataclass(frozen=True)
class EmbeddedSearchQuery:
    """A planned search query and the vector the embedding model computed from its text."""

    search_query: PlannedSearchQuery
    vector: tuple[float, ...]


@dataclass(frozen=True)
class EmbeddedQuestionMessage(Message):
    """A request whose search queries each have their vector."""

    metadata: RequestMetadata
    rewriting: RewritingReport | None
    search_queries: tuple[EmbeddedSearchQuery, ...]
