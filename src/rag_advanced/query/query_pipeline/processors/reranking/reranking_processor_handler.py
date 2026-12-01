"""RerankingProcessorHandler, which keeps the top_k candidates of all search queries for the answer."""

from yapypl import ProcessorHandler

from rag_advanced.db.collection_definition import FoundChunk
from rag_advanced.query.query_pipeline.processors.reranking.strategy.reranking_strategy import RerankingStrategy
from rag_advanced.query.query_pipeline.shared.messages.reranked_chunks_message import (
    RerankedChunksMessage,
    RerankingReport,
)
from rag_advanced.query.query_pipeline.shared.messages.retrieved_chunks_message import RetrievedChunksMessage
from rag_advanced.settings import QueryDefaults


class RerankingProcessorHandler(ProcessorHandler[RetrievedChunksMessage, RerankedChunksMessage]):
    """Reranks the candidates against the original question; an answer that breaks the form is repaired, not fatal."""

    def __init__(self, query_defaults_settings: QueryDefaults, reranking_strategy: RerankingStrategy) -> None:
        super().__init__(name="reranking", description="keeps the candidates that best answer the original question")
        self._top_k = query_defaults_settings.top_k
        self._reranking_strategy = reranking_strategy

    def handle(self, message: RetrievedChunksMessage) -> RerankedChunksMessage:
        candidates = _candidates_in_retrieval_order(message)
        reranking = self._reranking(message.metadata.question, candidates)
        return RerankedChunksMessage(
            metadata=message.metadata,
            rewriting=message.rewriting,
            search_queries=message.search_queries,
            reranking=reranking,
        )

    def _reranking(self, question: str, candidates: list[FoundChunk]) -> RerankingReport:
        if not candidates:
            return RerankingReport(candidate_count=0, kept=(), repairs=())
        answer = self._reranking_strategy.rerank(question, candidates, self._top_k)
        candidates_by_id = {chunk.chunk_id: chunk for chunk in candidates}
        repairs: list[str] = []

        known = [chunk_id for chunk_id in answer if chunk_id in candidates_by_id]
        unknown_count = len(answer) - len(known)
        if unknown_count == 1:
            repairs.append("reranking: dropped 1 id that is not a candidate")
        elif unknown_count > 1:
            repairs.append(f"reranking: dropped {unknown_count} ids that are not candidates")
        unique = list(dict.fromkeys(known))
        repeat_count = len(known) - len(unique)
        if repeat_count:
            repairs.append(f"reranking: dropped {repeat_count} repeated id{'' if repeat_count == 1 else 's'}")
        if len(unique) > self._top_k:
            repairs.append(f"reranking: kept the first {self._top_k} of {len(unique)} ids")
            unique = unique[: self._top_k]

        if unique:
            kept = tuple(candidates_by_id[chunk_id] for chunk_id in unique)
        else:
            kept = tuple(candidates[: self._top_k])
            repairs.append(
                f"reranking: the model named no candidate; kept the first {len(kept)} candidates in retrieval order"
            )
        return RerankingReport(candidate_count=len(candidates), kept=kept, repairs=tuple(repairs))


def _candidates_in_retrieval_order(message: RetrievedChunksMessage) -> list[FoundChunk]:
    """The candidates of the first search query by rank, then those of each next one not listed yet."""
    candidates: dict[str, FoundChunk] = {}
    for retrieved in message.search_queries:
        for chunk in retrieved.candidates:
            candidates.setdefault(chunk.chunk_id, chunk)
    return list(candidates.values())
