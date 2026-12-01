"""Tests of ChunkDatabase that need no Weaviate: how it turns the client's errors at opening into its own."""

import pytest

from rag_advanced.db import chunk_database
from rag_advanced.db.chunk_database import ChunkDatabase, DatabaseUnavailableError
from rag_advanced.settings import Weaviate

WEAVIATE_SETTINGS = Weaviate(host="127.0.0.1", http_port=8080, grpc_port=50051, collection="NovaOpsChunk")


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
