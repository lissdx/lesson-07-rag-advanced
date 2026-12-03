"""Tests of WeaviateDatabase that need no Weaviate: how it turns the client's errors at opening into its own,
and the collection it works on for each kind."""

import pytest

from rag_advanced.db import weaviate_database
from rag_advanced.db.collection_definition import CollectionKind
from rag_advanced.db.weaviate_database import DatabaseUnavailableError, WeaviateDatabase
from rag_advanced.settings import Weaviate, WeaviateCollections

WEAVIATE_SETTINGS = Weaviate(
    host="127.0.0.1",
    http_port=8080,
    grpc_port=50051,
    collections=WeaviateCollections(chunks="NovaOpsChunk", subjects="NovaOpsSubject"),
)


def test_weaviate_database_raises_rest_unavailable_when_the_rest_port_refuses(monkeypatch):
    def refuse(**connection):
        # What weaviate-client 4.25.1 raises when the REST port refuses (weaviate/connect/v4.py:456).
        # The class is taken from weaviate_database, the module that opens the client.
        raise weaviate_database.WeaviateConnectionError("Error: [Errno 61] Connection refused.")

    monkeypatch.setattr(weaviate_database.weaviate, "connect_to_local", refuse)
    with pytest.raises(DatabaseUnavailableError) as raised:
        with WeaviateDatabase(WEAVIATE_SETTINGS, CollectionKind.CHUNKS):
            pass
    assert (raised.value.protocol, raised.value.host, raised.value.port) == ("REST", "127.0.0.1", 8080)
    assert "Connection refused" in str(raised.value)


@pytest.mark.parametrize(
    ("kind", "collection_name"),
    [(CollectionKind.CHUNKS, "NovaOpsChunk"), (CollectionKind.SUBJECTS, "NovaOpsSubject")],
)
def test_weaviate_database_works_on_the_collection_of_its_kind(kind, collection_name):
    database = WeaviateDatabase(WEAVIATE_SETTINGS, kind)
    assert database.kind is kind
    assert database.collection_name == collection_name
