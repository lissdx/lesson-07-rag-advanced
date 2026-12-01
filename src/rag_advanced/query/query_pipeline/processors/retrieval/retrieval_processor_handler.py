"""RetrievalProcessorHandler, which finds the candidates of each search query."""

from dataclasses import replace

from yapypl import ProcessorHandler

from rag_advanced.db.chunk_database import ChunkFilter
from rag_advanced.query.query_pipeline.processors.retrieval.strategy.retrieval_strategy import RetrievalStrategy
from rag_advanced.query.query_pipeline.shared.messages.embedded_question_message import (
    EmbeddedQuestionMessage,
    EmbeddedSearchQuery,
)
from rag_advanced.query.query_pipeline.shared.messages.request_metadata import RequestMetadata
from rag_advanced.query.query_pipeline.shared.messages.retrieved_chunks_message import (
    RetrievedChunksMessage,
    RetrievedSearchQuery,
    SubjectFilterRetry,
)
from rag_advanced.settings import QueryDefaults


class RetrievalProcessorHandler(ProcessorHandler[EmbeddedQuestionMessage, RetrievedChunksMessage]):
    """Retrieves each search query with the access filter, its subject filter and the request's recency filter.

    The access filter and the recency filter are on every search. When the subject
    filter leaves nothing, the search runs again without it, and the message records it.
    """

    def __init__(self, query_defaults_settings: QueryDefaults, retrieval_strategy: RetrievalStrategy) -> None:
        super().__init__(name="retrieval", description="finds the candidates of each search query")
        self._retrieve_n = query_defaults_settings.retrieve_n
        self._retrieval_strategy = retrieval_strategy

    def handle(self, message: EmbeddedQuestionMessage) -> RetrievedChunksMessage:
        search_queries = tuple(self._retrieved(embedded, message.metadata) for embedded in message.search_queries)
        return RetrievedChunksMessage(metadata=message.metadata, rewriting=message.rewriting, search_queries=search_queries)

    def _retrieved(self, embedded: EmbeddedSearchQuery, metadata: RequestMetadata) -> RetrievedSearchQuery:
        search_query = embedded.search_query
        chunk_filter = ChunkFilter(
            groups=metadata.groups,
            subjects=search_query.subjects,
            recency_range=metadata.recency_range,
        )
        candidates = self._retrieval_strategy.retrieve(search_query.text, embedded.vector, chunk_filter, self._retrieve_n)
        subject_filter_retry = None
        if not candidates and search_query.subjects:
            without_subjects = replace(chunk_filter, subjects=())
            candidates = self._retrieval_strategy.retrieve(
                search_query.text, embedded.vector, without_subjects, self._retrieve_n
            )
            subject_filter_retry = SubjectFilterRetry(subjects=search_query.subjects, candidate_count=len(candidates))
        return RetrievedSearchQuery(
            search_query=search_query,
            candidates=tuple(candidates),
            subject_filter_retry=subject_filter_retry,
        )
