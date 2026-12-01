"""QueryRewritingProcessorHandler, which replaces the search queries with the ones the rewriting keeps."""

from yapypl import ProcessorHandler

from rag_advanced.query.query_pipeline.processors.rewriting.strategy.query_rewriting_strategy import (
    QueryRewritingStrategy,
)
from rag_advanced.query.query_pipeline.shared.messages.question_message import QuestionMessage, RewritingReport
from rag_advanced.settings import QueryDefaults


class QueryRewritingProcessorHandler(ProcessorHandler[QuestionMessage, QuestionMessage]):
    """Rewrites the original question and repairs an answer that breaks the form, saying how."""

    def __init__(self, query_defaults_settings: QueryDefaults, query_rewriting_strategy: QueryRewritingStrategy) -> None:
        super().__init__(name="query-rewriting", description="turns the question into focused search queries")
        self._max_queries = query_defaults_settings.rewriting_max_queries
        self._query_rewriting_strategy = query_rewriting_strategy

    def handle(self, message: QuestionMessage) -> QuestionMessage:
        question = message.metadata.question
        returned = tuple(self._query_rewriting_strategy.rewrite(question, self._max_queries))
        repairs: list[str] = []

        kept = [search_query.strip() for search_query in returned if search_query.strip()]
        dropped_count = len(returned) - len(kept)
        if dropped_count:
            noun = "query" if dropped_count == 1 else "queries"
            repairs.append(f"rewriting: dropped {dropped_count} empty search {noun}")
        if len(kept) > self._max_queries:
            repairs.append(f"rewriting: kept the first {self._max_queries} of {len(kept)} search queries")
            kept = kept[: self._max_queries]
        if not kept:
            if returned:
                repairs.append("rewriting: no search query is left; kept the original question")
            else:
                repairs.append("rewriting: the model returned no search query; kept the original question")
            kept = [question]

        report = RewritingReport(returned=returned, kept=tuple(kept), repairs=tuple(repairs))
        return QuestionMessage(metadata=message.metadata, search_queries=tuple(kept), rewriting=report)
