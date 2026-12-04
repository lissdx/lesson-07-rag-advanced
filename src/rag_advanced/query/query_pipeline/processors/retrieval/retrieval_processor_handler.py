"""RetrievalProcessorHandler, which finds the candidates of each search query."""

from dataclasses import replace

from yapypl import ProcessorHandler

from rag_advanced.db.chunk_database import ChunkFilter
from rag_advanced.query.query_pipeline.processors.retrieval.strategy.retrieval_strategy import RetrievalStrategy
from rag_advanced.query.query_pipeline.shared.messages.planned_question_message import (
    PlannedEmbeddedSearchQuery,
    PlannedQuestionMessage,
)
from rag_advanced.query.query_pipeline.shared.messages.request_metadata import RequestMetadata
from rag_advanced.query.query_pipeline.shared.messages.retrieved_chunks_message import (
    RetrievedChunksMessage,
    RetrievedSearchQuery,
    SubjectFilterRetry,
)
from rag_advanced.settings import QueryDefaults


class RetrievalProcessorHandler(ProcessorHandler[PlannedQuestionMessage, RetrievedChunksMessage]):
    """Retrieves each search query with its vector, the access filter, its subject filter and the request's recency
    filter.

    The access filter and the recency filter are on every search. When the subject
    filter leaves nothing, the search runs again without it, and the message records it.
    """

    def __init__(self, query_defaults_settings: QueryDefaults, retrieval_strategy: RetrievalStrategy) -> None:
        super().__init__(name="retrieval", description="finds the candidates of each search query")
        self._retrieve_n = query_defaults_settings.retrieve_n
        self._retrieval_strategy = retrieval_strategy

    def handle(self, message: PlannedQuestionMessage) -> RetrievedChunksMessage:
        search_queries = tuple(self._retrieved(planned, message.metadata) for planned in message.search_queries)
        return RetrievedChunksMessage(metadata=message.metadata, rewriting=message.rewriting, search_queries=search_queries)

    def _retrieved(self, planned: PlannedEmbeddedSearchQuery, metadata: RequestMetadata) -> RetrievedSearchQuery:
        search_query = planned.search_query
        # The chunks hold the names of their subjects, so the subject filter is by name.
        subject_names = tuple(subject.name for subject in search_query.subjects)
        chunk_filter = ChunkFilter(
            groups=metadata.groups,
            subjects=subject_names,
            recency_range=metadata.recency_range,
        )
        candidates = self._retrieval_strategy.retrieve(search_query.text, planned.vector, chunk_filter, self._retrieve_n)
        subject_filter_retry = None
        if not candidates and subject_names:
            without_subjects = replace(chunk_filter, subjects=())
            candidates = self._retrieval_strategy.retrieve(
                search_query.text, planned.vector, without_subjects, self._retrieve_n
            )
            subject_filter_retry = SubjectFilterRetry(subjects=subject_names, candidate_count=len(candidates))
        return RetrievedSearchQuery(
            search_query=search_query,
            candidates=tuple(candidates),
            subject_filter_retry=subject_filter_retry,
        )
