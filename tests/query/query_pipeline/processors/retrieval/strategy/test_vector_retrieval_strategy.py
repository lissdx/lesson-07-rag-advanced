"""Tests of VectorRetrievalStrategy, with a stub database."""

from datetime import date

from rag_advanced.db.chunk_database import ChunkFilter
from rag_advanced.db.collection_definition import Audience, FoundChunk
from rag_advanced.query.query_pipeline.processors.retrieval.strategy.vector_retrieval_strategy import (
    VectorRetrievalStrategy,
)

CHUNK_FILTER = ChunkFilter(groups=(Audience.ALL,), subjects=(), recency_range=None)
CHUNK = FoundChunk(
    chunk_id="a",
    rank=1,
    text="Promotion cycles run twice per year.",
    source="handbook/making-a-career.md",
    corpus="handbook",
    audience=Audience.ALL,
    last_updated=date(2024, 2, 21),
    subjects=("careers_titles_and_promotions",),
)


class StubChunkDatabase:
    """Returns one chunk for a vector search and records each search in `log`."""

    def __init__(self) -> None:
        self.log: list[tuple] = []

    def search_by_vector(self, vector, chunk_filter, limit):
        self.log.append(("search_by_vector", tuple(vector), chunk_filter, limit))
        return [CHUNK]

    def search_by_keywords(self, text, chunk_filter, limit):
        self.log.append(("search_by_keywords", text, chunk_filter, limit))
        return []


def test_vector_retrieval_strategy_retrieve_makes_one_vector_search():
    database = StubChunkDatabase()
    assert VectorRetrievalStrategy(database).retrieve("promotions", (1.0, 0.0), CHUNK_FILTER, 10) == [CHUNK]
    assert database.log == [("search_by_vector", (1.0, 0.0), CHUNK_FILTER, 10)]
