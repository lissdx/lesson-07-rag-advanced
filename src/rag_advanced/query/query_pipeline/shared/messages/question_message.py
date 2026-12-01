"""QuestionMessage, a request with its search queries, and RewritingReport, what the rewriting did to them."""

from dataclasses import dataclass

from yapypl import Message

from rag_advanced.query.query_pipeline.shared.messages.request_metadata import RequestMetadata


@dataclass(frozen=True)
class RewritingReport:
    """The search queries the rewriting model returned, the ones kept, and each repair of the answer."""

    returned: tuple[str, ...]  # as the model gave them
    kept: tuple[str, ...]
    repairs: tuple[str, ...]  # one line per repair; empty when the answer needed none


@dataclass(frozen=True)
class QuestionMessage(Message):
    """A request and its search queries: the original question, or the ones the rewriting kept."""

    metadata: RequestMetadata
    search_queries: tuple[str, ...]
    rewriting: RewritingReport | None  # None: the pipeline has no rewriting step
