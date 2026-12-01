"""The one owner of the Weaviate client of the project.

`ChunkDatabase` opens the client with the connection of the settings and holds
the operations on the chunk collection. The client and every other object of
weaviate-client stay inside this module: the operations take and return
values of the project.
"""

from collections.abc import Iterator
from contextlib import contextmanager
from typing import Self

import weaviate
from weaviate.classes.config import Configure, DataType, Property, Tokenization, VectorDistances
from weaviate.exceptions import WeaviateConnectionError, WeaviateGRPCUnavailableError, WeaviateStartUpError
from weaviate.outputs.config import CollectionConfig

from rag_advanced.db.collection_definition import (
    CHUNK_COLLECTION_DEFINITION,
    CollectionDefinition,
    CollectionState,
    PropertyDefinition,
    VectorDefinition,
    compare_collection,
)
from rag_advanced.settings import Weaviate


class DatabaseUnavailableError(Exception):
    """Weaviate did not answer over one protocol."""

    def __init__(self, protocol: str, host: str, port: int, reason: str) -> None:
        super().__init__(f"Weaviate does not answer over {protocol} at {host}:{port}: {reason}")
        self.protocol = protocol  # "REST" or "gRPC"
        self.host = host
        self.port = port


class ChunkDatabase:
    """The chunk collection in Weaviate, reached through the one client of the project.

    Used as a context manager: entering opens the client, which checks that
    Weaviate answers over REST and then over gRPC; leaving closes it, also
    after an error.
    """

    def __init__(self, weaviate_settings: Weaviate) -> None:
        self._weaviate_settings = weaviate_settings
        self._client: weaviate.WeaviateClient | None = None

    def __enter__(self) -> Self:
        settings = self._weaviate_settings
        try:
            # With its init checks on, the client asks REST first (the OIDC configuration, then /v1/meta),
            # then pings gRPC. A refused REST port raises WeaviateConnectionError; a REST error after
            # the connection, WeaviateStartUpError.
            self._client = weaviate.connect_to_local(
                host=settings.host,
                port=settings.http_port,
                grpc_port=settings.grpc_port,
            )
        except WeaviateGRPCUnavailableError as error:
            raise DatabaseUnavailableError("gRPC", settings.host, settings.grpc_port, error.message) from error
        except (WeaviateConnectionError, WeaviateStartUpError) as error:
            raise DatabaseUnavailableError("REST", settings.host, settings.http_port, error.message) from error
        return self

    def __exit__(self, *exc_info: object) -> None:
        if self._client is not None:
            self._client.close()
            self._client = None

    def check_collection(self) -> CollectionState:
        """Return the state of the collection: missing, matching the definition, or differing from it."""
        name = self._weaviate_settings.collection
        client = self._opened_client()
        with self._rest_errors():
            if not client.collections.exists(name):
                return compare_collection(name, None)
            config = client.collections.export_config(name)
        return compare_collection(name, _definition_of(config))

    def create_collection(self) -> None:
        """Create the collection from the definition."""
        client = self._opened_client()
        with self._rest_errors():
            client.collections.create(
                self._weaviate_settings.collection,
                properties=[_property_of(prop) for prop in CHUNK_COLLECTION_DEFINITION.properties],
                vector_config=[_vector_config_of(vector) for vector in CHUNK_COLLECTION_DEFINITION.vectors],
            )

    def delete_collection(self) -> None:
        """Delete the collection with all its chunks."""
        client = self._opened_client()
        with self._rest_errors():
            client.collections.delete(self._weaviate_settings.collection)

    def _opened_client(self) -> weaviate.WeaviateClient:
        if self._client is None:
            raise RuntimeError("ChunkDatabase is used outside its with block")
        return self._client

    @contextmanager
    def _rest_errors(self) -> Iterator[None]:
        """Turn a lost connection during an operation into DatabaseUnavailableError."""
        try:
            yield
        except WeaviateConnectionError as error:
            settings = self._weaviate_settings
            raise DatabaseUnavailableError("REST", settings.host, settings.http_port, error.message) from error


def _property_of(definition: PropertyDefinition) -> Property:
    return Property(
        name=definition.name,
        data_type=DataType(definition.data_type),
        tokenization=Tokenization(definition.tokenization) if definition.tokenization is not None else None,
        index_filterable=definition.filterable,
        index_searchable=definition.searchable,
        index_range_filters=definition.range_filterable,
    )


def _vector_config_of(definition: VectorDefinition):
    if definition.vectorizer != "none":
        raise ValueError(f"vector {definition.name!r}: only vectorizer 'none' is supported, not {definition.vectorizer!r}")
    return Configure.Vectors.self_provided(
        name=definition.name,
        vector_index_config=Configure.VectorIndex.hnsw(distance_metric=VectorDistances(definition.distance)),
    )


def _definition_of(config: CollectionConfig) -> CollectionDefinition:
    """The definition that a collection read back from Weaviate has, in the project's values."""
    properties = tuple(
        PropertyDefinition(
            name=prop.name,
            data_type=_value(prop.data_type),
            tokenization=_value(prop.tokenization) if prop.tokenization is not None else None,
            filterable=prop.index_filterable,
            searchable=prop.index_searchable,
            range_filterable=prop.index_range_filters,
        )
        for prop in config.properties
    )
    vectors = tuple(
        VectorDefinition(
            name=name,
            vectorizer=_value(vector.vectorizer.vectorizer),
            distance=_value(getattr(vector.vector_index_config, "distance_metric", None)),
        )
        for name, vector in (config.vector_config or {}).items()
    )
    return CollectionDefinition(properties=properties, vectors=vectors)


def _value(item: object) -> str:
    """The plain name of a value of weaviate-client: an enum's value, or the text itself."""
    return str(getattr(item, "value", item))
