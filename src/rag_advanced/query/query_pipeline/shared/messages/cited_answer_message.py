"""CitedAnswerMessage, the final message of query, and Citations, the names its answer cites."""

from dataclasses import dataclass

from yapypl import Message

from rag_advanced.query.query_pipeline.shared.messages.question_message import RewritingReport
from rag_advanced.query.query_pipeline.shared.messages.reranked_chunks_message import RerankingReport
from rag_advanced.query.query_pipeline.shared.messages.request_metadata import RequestMetadata
from rag_advanced.query.query_pipeline.shared.messages.retrieved_chunks_message import RetrievedSearchQuery


@dataclass(frozen=True)
class Citations:
    """The names the answer cites: the sources of kept chunks, and every other name."""

    sources: tuple[str, ...]  # each once, in the order of first citation
    unknown: tuple[str, ...]  # each once, in the order of first citation


@dataclass(frozen=True)
class CitedAnswerMessage(Message):
    """The final message: everything the steps did for a request, the answer and its citations."""

    metadata: RequestMetadata
    rewriting: RewritingReport | None
    search_queries: tuple[RetrievedSearchQuery, ...]
    reranking: RerankingReport
    answer: str
    citations: Citations
