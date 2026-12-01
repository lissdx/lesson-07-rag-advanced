"""HybridRetrievalStrategy, a vector search and a BM25 search fused by reciprocal-rank fusion (design D4)."""

import math
from collections.abc import Sequence
from dataclasses import replace

from rag_advanced.db.chunk_database import ChunkDatabase, ChunkFilter
from rag_advanced.db.collection_definition import FoundChunk
from rag_advanced.query.query_pipeline.processors.retrieval.strategy.retrieval_strategy import RetrievalStrategy

# The constant of reciprocal-rank fusion, as in the original paper (Cormack, Clarke and Büttcher, 2009).
_RRF_K = 60


class HybridRetrievalStrategy(RetrievalStrategy):
    """Searches by vector and by BM25, each for up to `limit` chunks with the same filter, and fuses the two lists."""

    def __init__(self, chunk_database: ChunkDatabase) -> None:
        self._chunk_database = chunk_database

    def retrieve(self, text: str, vector: Sequence[float], chunk_filter: ChunkFilter, limit: int) -> list[FoundChunk]:
        vector_chunks = self._chunk_database.search_by_vector(vector, chunk_filter, limit)
        keyword_chunks = self._chunk_database.search_by_keywords(text, chunk_filter, limit)
        return _fused(vector_chunks, keyword_chunks, limit)


def _fused(vector_chunks: list[FoundChunk], keyword_chunks: list[FoundChunk], limit: int) -> list[FoundChunk]:
    """The first `limit` chunks of both lists by the sum of 1 / (k + rank), ranked anew from 1.

    Ties go to the better rank in the vector list, then in the BM25 list; a chunk
    missing from a list counts as ranked after every chunk of it.
    """
    vector_ranks = {chunk.chunk_id: chunk.rank for chunk in vector_chunks}
    keyword_ranks = {chunk.chunk_id: chunk.rank for chunk in keyword_chunks}
    chunks: dict[str, FoundChunk] = {}
    for chunk in (*vector_chunks, *keyword_chunks):
        chunks.setdefault(chunk.chunk_id, chunk)

    def order(chunk_id: str) -> tuple[float, float, float]:
        score = sum(1 / (_RRF_K + ranks[chunk_id]) for ranks in (vector_ranks, keyword_ranks) if chunk_id in ranks)
        return (-score, vector_ranks.get(chunk_id, math.inf), keyword_ranks.get(chunk_id, math.inf))

    ordered = sorted(chunks, key=order)[:limit]
    return [replace(chunks[chunk_id], rank=rank) for rank, chunk_id in enumerate(ordered, start=1)]
