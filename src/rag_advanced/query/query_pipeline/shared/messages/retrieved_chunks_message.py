"""RetrievedChunksMessage, a request whose search queries have their candidates."""

from dataclasses import dataclass

from yapypl import Message

from rag_advanced.db.collection_definition import FoundChunk
from rag_advanced.query.query_pipeline.shared.messages.planned_question_message import PlannedSearchQuery
from rag_advanced.query.query_pipeline.shared.messages.question_message import RewritingReport
from rag_advanced.query.query_pipeline.shared.messages.request_metadata import RequestMetadata


@dataclass(frozen=True)
class SubjectFilterRetry:
    """A search with planned subjects that found nothing, and what the search again without them found."""

    subjects: tuple[str, ...]  # the planned subjects, with which the search found no candidate
    candidate_count: int  # the candidates of the search again without the subject filter


@dataclass(frozen=True)
class RetrievedSearchQuery:
    """A planned search query and its candidates in retrieval order."""

    search_query: PlannedSearchQuery
    candidates: tuple[FoundChunk, ...]
    subject_filter_retry: SubjectFilterRetry | None  # None: no search again


@dataclass(frozen=True)
class RetrievedChunksMessage(Message):
    """A request whose search queries each have their candidates."""

    metadata: RequestMetadata
    rewriting: RewritingReport | None
    search_queries: tuple[RetrievedSearchQuery, ...]
