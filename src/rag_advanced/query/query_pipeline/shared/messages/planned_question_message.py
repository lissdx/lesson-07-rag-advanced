"""PlannedQuestionMessage, a request whose search queries have their planned subjects."""

from dataclasses import dataclass

from yapypl import Message

from rag_advanced.query.query_pipeline.shared.messages.question_message import RewritingReport
from rag_advanced.query.query_pipeline.shared.messages.request_metadata import RequestMetadata


@dataclass(frozen=True)
class PlannedSearchQuery:
    """A search query and the subjects of its subject filter, or why it has none."""

    text: str
    subjects: tuple[str, ...]  # empty: searched without the subject filter
    no_subjects_reason: str | None  # None when subjects are given


@dataclass(frozen=True)
class PlannedQuestionMessage(Message):
    """A request whose search queries each have their planned subjects."""

    metadata: RequestMetadata
    rewriting: RewritingReport | None
    search_queries: tuple[PlannedSearchQuery, ...]
