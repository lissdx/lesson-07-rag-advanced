"""The server's test doubles and fixtures: the strategies, the subject collection and the query resources of a run,
so that no test of the server opens a resource, needs an OpenAI key or a running Weaviate, or calls a model."""

import dataclasses
import threading
import time
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from datetime import date

import pytest
from fastapi.testclient import TestClient

from rag_advanced.db.chunk_database import ChunkFilter
from rag_advanced.db.collection_definition import Audience, FoundChunk, FoundSubject
from rag_advanced.query.main import CheckedSubjectCollection, QueryStrategies
from rag_advanced.query.query_pipeline.processors.answering.strategy.answering_strategy import AnsweringStrategy
from rag_advanced.query.query_pipeline.processors.query_embedding.strategy.query_embedding_strategy import (
    QueryEmbeddingStrategy,
)
from rag_advanced.query.query_pipeline.processors.reranking.strategy.reranking_strategy import RerankingStrategy
from rag_advanced.query.query_pipeline.processors.retrieval.strategy.retrieval_strategy import RetrievalStrategy
from rag_advanced.query.query_pipeline.processors.rewriting.strategy.query_rewriting_strategy import (
    QueryRewritingStrategy,
)
from rag_advanced.server import main as server_main
from rag_advanced.server.query.query_resources import QueryResources
from rag_advanced.settings import Settings

STUB_ANSWER = (
    "Severance is 4 weeks of base pay [handbook/severance.md]. "
    "A promotion follows the career guide [handbook/making-a-career.md]. "
    "The rest is elsewhere [nowhere.md]."
)
SECRET_FAILURE = "the index at /srv/secret/index is broken"


class StubQueryRewritingStrategy(QueryRewritingStrategy):
    """Keeps the question as its one search query."""

    def rewrite(self, question: str, max_queries: int) -> tuple[str, ...]:
        return (question,)


class StubQueryEmbeddingStrategy(QueryEmbeddingStrategy):
    """Gives every text the same vector."""

    def embed(self, text: str) -> tuple[float, ...]:
        return (0.1, 0.2, 0.3)


class StubRetrievalStrategy(RetrievalStrategy):
    """Finds three chunks of two handbook files; records the filter of each search."""

    def __init__(self) -> None:
        self.chunk_filters: list[ChunkFilter] = []

    def retrieve(self, text: str, vector: Sequence[float], chunk_filter: ChunkFilter, limit: int) -> list[FoundChunk]:
        self.chunk_filters.append(chunk_filter)
        sources = ("handbook/severance.md", "handbook/making-a-career.md", "handbook/severance.md")
        return [
            FoundChunk(
                chunk_id=f"chunk-{rank}",
                rank=rank,
                text=f"The text of chunk {rank}.",
                source=source,
                corpus="handbook",
                audience=Audience.ALL,
                last_updated=date(2025, 1, 1),
                subjects=("pay_and_benefits",),
            )
            for rank, source in enumerate(sources, start=1)
        ][:limit]


class StubRerankingStrategy(RerankingStrategy):
    """Keeps the first top_k candidates."""

    def rerank(self, question: str, candidates: Sequence[FoundChunk], top_k: int) -> tuple[str, ...]:
        return tuple(chunk.chunk_id for chunk in candidates[:top_k])


class StubAnsweringStrategy(AnsweringStrategy):
    """Answers with STUB_ANSWER, which cites two handbook files and one unknown name."""

    def answer(self, question: str, kept_chunks: Sequence[FoundChunk]) -> str:
        return STUB_ANSWER


class FailingRerankingStrategy(StubRerankingStrategy):
    """Raises an error whose text names a path, which must not reach the page: on every call, or on its first
    `failure_count` calls only, and then reranks as the stub does."""

    def __init__(self, failure_count: int | None = None) -> None:
        self._remaining_failures = failure_count

    def rerank(self, question: str, candidates: Sequence[FoundChunk], top_k: int) -> tuple[str, ...]:
        if self._remaining_failures is None:
            raise RuntimeError(SECRET_FAILURE)
        if self._remaining_failures > 0:
            self._remaining_failures -= 1
            raise RuntimeError(SECRET_FAILURE)
        return super().rerank(question, candidates, top_k)


class SleepingAnsweringStrategy(StubAnsweringStrategy):
    """Sleeps for `seconds`, then answers as the stub does."""

    def __init__(self, seconds: float) -> None:
        self.seconds = seconds

    def answer(self, question: str, kept_chunks: Sequence[FoundChunk]) -> str:
        time.sleep(self.seconds)
        return super().answer(question, kept_chunks)


class BlockingAnsweringStrategy(StubAnsweringStrategy):
    """Sets `started` when it is called, then waits for `release`, at most 10 seconds, and answers as the stub."""

    def __init__(self) -> None:
        self.started = threading.Event()
        self.release = threading.Event()

    def answer(self, question: str, kept_chunks: Sequence[FoundChunk]) -> str:
        self.started.set()
        self.release.wait(timeout=10)
        return super().answer(question, kept_chunks)


class StubSubjectDatabase:
    """Holds 9 subjects; every search finds the same two."""

    def count_subjects(self) -> int:
        return 9

    def search_by_vector(self, vector: Sequence[float], limit: int) -> list[FoundSubject]:
        return [FoundSubject("pay_and_benefits", 0.91), FoundSubject("career_and_growth", 0.89)][:limit]


def create_stub_query_resources() -> QueryResources:
    """The query resources of a run with every stub."""
    return QueryResources(
        query_strategies=QueryStrategies(
            query_rewriting=StubQueryRewritingStrategy(),
            query_embedding=StubQueryEmbeddingStrategy(),
            retrieval=StubRetrievalStrategy(),
            reranking=StubRerankingStrategy(),
            answering=StubAnsweringStrategy(),
        ),
        checked_subject_collection=CheckedSubjectCollection(subject_database=StubSubjectDatabase(), subject_count=9),
    )


@pytest.fixture
def stub_query_resources() -> QueryResources:
    """The query resources of a run with every stub; a test changes a strategy with with_strategy."""
    return create_stub_query_resources()


def with_strategy(query_resources: QueryResources, **strategies: object) -> QueryResources:
    """The query resources with the given strategies in place of theirs, such as answering=..."""
    return dataclasses.replace(
        query_resources, query_strategies=dataclasses.replace(query_resources.query_strategies, **strategies)
    )


@pytest.fixture
def replace_strategy():
    """with_strategy, for the test modules, which cannot import the conftest."""
    return with_strategy


@pytest.fixture
def failing_reranking_strategy() -> FailingRerankingStrategy:
    """A reranking strategy that fails on every call."""
    return FailingRerankingStrategy()


@pytest.fixture
def failing_once_reranking_strategy() -> FailingRerankingStrategy:
    """A reranking strategy that fails on its first call only."""
    return FailingRerankingStrategy(failure_count=1)


@pytest.fixture
def sleeping_answering_strategy() -> SleepingAnsweringStrategy:
    """An answering strategy that sleeps 0.3 seconds first."""
    return SleepingAnsweringStrategy(0.3)


@pytest.fixture
def blocking_answering_strategy() -> Iterator[BlockingAnsweringStrategy]:
    """An answering strategy that waits for its release; released at the end of the test, so no thread hangs."""
    strategy = BlockingAnsweringStrategy()
    yield strategy
    strategy.release.set()


class StubQueryResourcesOpener:
    """Stands in for open_query_resources: yields its query_resources, which a test may replace before the server
    starts, and counts its openings and closings."""

    def __init__(self) -> None:
        self.query_resources = create_stub_query_resources()
        self.opened = 0
        self.closed = 0

    @contextmanager
    def __call__(self, settings: Settings) -> Iterator[QueryResources]:
        self.opened += 1
        try:
            yield self.query_resources
        finally:
            self.closed += 1


@pytest.fixture(autouse=True)
def query_resources_opener(monkeypatch) -> StubQueryResourcesOpener:
    """For every test of the server: the opener in place of open_query_resources, and no OpenAI key."""
    opener = StubQueryResourcesOpener()
    monkeypatch.setattr(server_main, "open_query_resources", opener)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    return opener


@pytest.fixture
def client() -> Iterator[TestClient]:
    """A client of the app with the stub query resources; the dependency overrides of a test are reset after it."""
    try:
        with TestClient(server_main.app) as test_client:
            yield test_client
    finally:
        server_main.app.dependency_overrides = {}


@pytest.fixture
def secret_failure() -> str:
    """The text of FailingRerankingStrategy's error."""
    return SECRET_FAILURE


@pytest.fixture
def stub_answer() -> str:
    return STUB_ANSWER
