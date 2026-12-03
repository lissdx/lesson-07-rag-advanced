"""Tests of ChunkDatabase that need no Weaviate: its kind, and the searches that must not reach the client."""

from rag_advanced.db.chunk_database import ChunkDatabase, ChunkFilter
from rag_advanced.db.collection_definition import CollectionKind
from rag_advanced.settings import Weaviate, WeaviateCollections

WEAVIATE_SETTINGS = Weaviate(
    host="127.0.0.1",
    http_port=8080,
    grpc_port=50051,
    collections=WeaviateCollections(chunks="NovaOpsChunk", subjects="NovaOpsSubject"),
)
NO_GROUP = ChunkFilter(groups=(), subjects=(), recency_range=None)


def test_chunk_database_works_on_the_chunk_collection():
    database = ChunkDatabase(WEAVIATE_SETTINGS)
    assert database.kind is CollectionKind.CHUNKS
    assert database.collection_name == "NovaOpsChunk"


def test_chunk_database_search_by_vector_returns_nothing_for_no_group_without_the_client():
    # Not opened: reaching the client would raise "used outside its with block".
    assert ChunkDatabase(WEAVIATE_SETTINGS).search_by_vector((0.5, 0.5), NO_GROUP, limit=5) == []


def test_chunk_database_search_by_keywords_returns_nothing_for_no_group_without_the_client():
    assert ChunkDatabase(WEAVIATE_SETTINGS).search_by_keywords("O4", NO_GROUP, limit=5) == []
