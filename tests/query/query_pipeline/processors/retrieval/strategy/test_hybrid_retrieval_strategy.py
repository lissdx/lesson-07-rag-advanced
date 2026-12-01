"""Tests of HybridRetrievalStrategy: both searches and their reciprocal-rank fusion, with a stub database."""

from datetime import date

from rag_advanced.db.chunk_database import ChunkFilter
from rag_advanced.db.collection_definition import Audience, FoundChunk
from rag_advanced.query.query_pipeline.processors.retrieval.strategy.hybrid_retrieval_strategy import (
    HybridRetrievalStrategy,
)

CHUNK_FILTER = ChunkFilter(groups=(Audience.ALL,), subjects=("careers_titles_and_promotions",), recency_range=None)


def found(chunk_id: str, rank: int) -> FoundChunk:
    return FoundChunk(
        chunk_id=chunk_id,
        rank=rank,
        text=f"text of {chunk_id}",
        source=f"handbook/{chunk_id}.md",
        corpus="handbook",
        audience=Audience.ALL,
        last_updated=date(2025, 4, 13),
        subjects=("careers_titles_and_promotions",),
    )


def ranked(*chunk_ids: str) -> list[FoundChunk]:
    return [found(chunk_id, rank) for rank, chunk_id in enumerate(chunk_ids, start=1)]


class StubChunkDatabase:
    """Returns fixed vector and keyword results and records each search in `log`."""

    def __init__(self, vector_chunks: list[FoundChunk], keyword_chunks: list[FoundChunk]) -> None:
        self.vector_chunks = vector_chunks
        self.keyword_chunks = keyword_chunks
        self.log: list[tuple] = []

    def search_by_vector(self, vector, chunk_filter, limit):
        self.log.append(("search_by_vector", tuple(vector), chunk_filter, limit))
        return list(self.vector_chunks)

    def search_by_keywords(self, text, chunk_filter, limit):
        self.log.append(("search_by_keywords", text, chunk_filter, limit))
        return list(self.keyword_chunks)


def test_hybrid_retrieval_strategy_retrieve_makes_both_searches_with_the_same_filter_and_limit():
    database = StubChunkDatabase(ranked("a"), ranked("b"))
    HybridRetrievalStrategy(database).retrieve("O4 meeting", (1.0, 0.0), CHUNK_FILTER, 10)
    assert database.log == [
        ("search_by_vector", (1.0, 0.0), CHUNK_FILTER, 10),
        ("search_by_keywords", "O4 meeting", CHUNK_FILTER, 10),
    ]


def test_hybrid_retrieval_strategy_retrieve_fuses_by_reciprocal_rank_and_breaks_ties_by_the_vector_rank():
    # a: 1/61 + 1/63, c: 1/63 + 1/61, a tie that a wins by its vector rank 1;
    # b: 1/62 and d: 1/62, a tie that b wins because d is not in the vector list.
    database = StubChunkDatabase(ranked("a", "b", "c"), ranked("c", "d", "a"))
    fused = HybridRetrievalStrategy(database).retrieve("text", (1.0,), CHUNK_FILTER, 10)
    assert [chunk.chunk_id for chunk in fused] == ["a", "c", "b", "d"]
    assert [chunk.rank for chunk in fused] == [1, 2, 3, 4]


def test_hybrid_retrieval_strategy_retrieve_ranks_a_chunk_of_both_lists_above_a_chunk_of_one():
    database = StubChunkDatabase(ranked("a", "b"), ranked("b", "c"))
    fused = HybridRetrievalStrategy(database).retrieve("text", (1.0,), CHUNK_FILTER, 10)
    assert [chunk.chunk_id for chunk in fused] == ["b", "a", "c"]


def test_hybrid_retrieval_strategy_retrieve_keeps_the_first_of_the_limit():
    database = StubChunkDatabase(ranked("a", "b", "c"), ranked("c", "d", "a"))
    fused = HybridRetrievalStrategy(database).retrieve("text", (1.0,), CHUNK_FILTER, 3)
    assert [chunk.chunk_id for chunk in fused] == ["a", "c", "b"]
    assert [chunk.rank for chunk in fused] == [1, 2, 3]


def test_hybrid_retrieval_strategy_retrieve_returns_nothing_when_both_searches_find_nothing():
    assert HybridRetrievalStrategy(StubChunkDatabase([], [])).retrieve("text", (1.0,), CHUNK_FILTER, 10) == []
