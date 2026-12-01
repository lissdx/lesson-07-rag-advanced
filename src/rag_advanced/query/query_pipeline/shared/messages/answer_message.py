"""AnswerMessage, a request with the answer the answering model wrote."""

from dataclasses import dataclass

from yapypl import Message

from rag_advanced.query.query_pipeline.shared.messages.question_message import RewritingReport
from rag_advanced.query.query_pipeline.shared.messages.reranked_chunks_message import RerankingReport
from rag_advanced.query.query_pipeline.shared.messages.request_metadata import RequestMetadata
from rag_advanced.query.query_pipeline.shared.messages.retrieved_chunks_message import RetrievedSearchQuery


@dataclass(frozen=True)
class AnswerMessage(Message):
    """A reranked request and the answer to its original question."""

    metadata: RequestMetadata
    rewriting: RewritingReport | None
    search_queries: tuple[RetrievedSearchQuery, ...]
    reranking: RerankingReport
    answer: str
