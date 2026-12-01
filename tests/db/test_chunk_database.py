"""Tests of ChunkDatabase that need no Weaviate: how it turns the client's errors at opening into its own,
and the searches that must not reach the client."""

import pytest

from rag_advanced.db import chunk_database
from rag_advanced.db.chunk_database import ChunkDatabase, ChunkFilter, DatabaseUnavailableError
from rag_advanced.settings import Weaviate

WEAVIATE_SETTINGS = Weaviate(host="127.0.0.1", http_port=8080, grpc_port=50051, collection="NovaOpsChunk")
NO_GROUP = ChunkFilter(groups=(), subjects=(), recency_range=None)


def test_chunk_database_raises_rest_unavailable_when_the_rest_port_refuses(monkeypatch):
    def refuse(**connection):
        # What weaviate-client 4.25.1 raises when the REST port refuses (weaviate/connect/v4.py:456).
        # The class is taken from chunk_database, the only module that imports weaviate-client.
        raise chunk_database.WeaviateConnectionError("Error: [Errno 61] Connection refused.")

    monkeypatch.setattr(chunk_database.weaviate, "connect_to_local", refuse)
    with pytest.raises(DatabaseUnavailableError) as raised:
        with ChunkDatabase(WEAVIATE_SETTINGS):
            pass
    assert (raised.value.protocol, raised.value.host, raised.value.port) == ("REST", "127.0.0.1", 8080)
    assert "Connection refused" in str(raised.value)


def test_chunk_database_search_by_vector_returns_nothing_for_no_group_without_the_client():
    # Not opened: reaching the client would raise "used outside its with block".
    assert ChunkDatabase(WEAVIATE_SETTINGS).search_by_vector((0.5, 0.5), NO_GROUP, limit=5) == []


def test_chunk_database_search_by_keywords_returns_nothing_for_no_group_without_the_client():
    assert ChunkDatabase(WEAVIATE_SETTINGS).search_by_keywords("O4", NO_GROUP, limit=5) == []
