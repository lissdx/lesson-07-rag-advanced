"""RerankedChunksMessage, a request with the chunks the reranker kept, and RerankingReport, what it did."""

from dataclasses import dataclass

from yapypl import Message

from rag_advanced.db.collection_definition import FoundChunk
from rag_advanced.query.query_pipeline.shared.messages.question_message import RewritingReport
from rag_advanced.query.query_pipeline.shared.messages.request_metadata import RequestMetadata
from rag_advanced.query.query_pipeline.shared.messages.retrieved_chunks_message import RetrievedSearchQuery


@dataclass(frozen=True)
class RerankingReport:
    """How many candidates the reranking was given, the chunks it kept in its order, and each repair."""

    candidate_count: int
    kept: tuple[FoundChunk, ...]
    repairs: tuple[str, ...]  # one line per repair; empty when the answer needed none


@dataclass(frozen=True)
class RerankedChunksMessage(Message):
    """A request with its retrieved search queries and the chunks the reranker kept."""

    metadata: RequestMetadata
    rewriting: RewritingReport | None
    search_queries: tuple[RetrievedSearchQuery, ...]
    reranking: RerankingReport
