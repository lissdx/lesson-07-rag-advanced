"""The one owner of the Weaviate client of the project, and the schema of one collection of a kind.

`WeaviateDatabase` opens the client with the connection of the settings and
holds the schema operations of the run's collection of its kind: check,
create, delete. It also holds the insert of a batch and the count, which both
kinds use (stage 7 design D3). `ChunkDatabase` and `SubjectDatabase` derive
from it and add the operations on chunks and on subjects. The client and every
other object of weaviate-client stay inside the package `db/`: the operations
take and return values of the project.
"""

from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Self

import weaviate
from weaviate.classes.config import Configure, DataType, Property, Tokenization, VectorDistances
from weaviate.classes.data import DataObject
from weaviate.exceptions import (
    WeaviateConnectionError,
    WeaviateGRPCUnavailableError,
    WeaviateInsertManyAllFailedError,
    WeaviateStartUpError,
)
from weaviate.outputs.config import CollectionConfig

from rag_advanced.db.collection_definition import (
    CollectionDefinition,
    CollectionKind,
    CollectionState,
    PropertyDefinition,
    VectorDefinition,
    collection_definition_of,
    collection_name_of,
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


@dataclass(frozen=True)
class InsertRefusal:
    """What Weaviate refused of an insert: how many objects, and the reason it gave for the first."""

    refused_count: int
    first_reason: str


class WeaviateDatabase:
    """The run's collection of one kind in Weaviate, reached through the one client of the project.

    Used as a context manager: entering opens the client, which checks that
    Weaviate answers over REST and then over gRPC; leaving closes it, also
    after an error.
    """

    def __init__(self, weaviate_settings: Weaviate, kind: CollectionKind) -> None:
        self._weaviate_settings = weaviate_settings
        self.kind = kind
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

    @property
    def collection_name(self) -> str:
        """The run's collection of the kind."""
        return collection_name_of(self._weaviate_settings, self.kind)

    def check_collection(self) -> CollectionState:
        """Return the state of the collection: missing, matching the definition of its kind, or differing from it."""
        name = self.collection_name
        definition = collection_definition_of(self.kind)
        client = self._opened_client()
        with self._rest_errors():
            if not client.collections.exists(name):
                return compare_collection(name, definition, None)
            config = client.collections.export_config(name)
        return compare_collection(name, definition, _definition_of(config))

    def create_collection(self) -> None:
        """Create the collection from the definition of its kind."""
        definition = collection_definition_of(self.kind)
        client = self._opened_client()
        with self._rest_errors():
            client.collections.create(
                self.collection_name,
                properties=[_property_of(prop) for prop in definition.properties],
                vector_config=[_vector_config_of(vector) for vector in definition.vectors],
            )

    def delete_collection(self) -> None:
        """Delete the collection with everything it holds."""
        client = self._opened_client()
        with self._rest_errors():
            client.collections.delete(self.collection_name)

    # For the subclasses in db/: the insert and the count, the opened client and the error mapping of an operation.

    def _insert_objects(self, data_objects: Sequence[DataObject]) -> InsertRefusal | None:
        """Insert `data_objects` in one insert_many; return what Weaviate refused, or None when it took them all."""
        client = self._opened_client()
        with self._rest_errors():
            collection = client.collections.use(self.collection_name)
            try:
                result = collection.data.insert_many(list(data_objects))
            except WeaviateInsertManyAllFailedError as error:
                return InsertRefusal(len(data_objects), error.message)
        if result.errors:
            return InsertRefusal(len(result.errors), result.errors[min(result.errors)].message)
        return None

    def _count_objects(self) -> int:
        """Return the number of objects the collection holds."""
        client = self._opened_client()
        with self._rest_errors():
            collection = client.collections.use(self.collection_name)
            return collection.aggregate.over_all(total_count=True).total_count or 0

    def _opened_client(self) -> weaviate.WeaviateClient:
        if self._client is None:
            raise RuntimeError(f"{type(self).__name__} is used outside its with block")
        return self._client

    @contextmanager
    def _rest_errors(self) -> Iterator[None]:
        """Turn a lost connection during an operation into DatabaseUnavailableError."""
        try:
            yield
        except WeaviateConnectionError as error:
            settings = self._weaviate_settings
            raise DatabaseUnavailableError("REST", settings.host, settings.http_port, error.message) from error

    @contextmanager
    def _search_errors(self) -> Iterator[None]:
        """Turn a lost connection during a search, which runs over gRPC, into DatabaseUnavailableError."""
        settings = self._weaviate_settings
        try:
            with self._rest_errors():
                yield
        except WeaviateGRPCUnavailableError as error:
            raise DatabaseUnavailableError("gRPC", settings.host, settings.grpc_port, error.message) from error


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
    distance_metric = VectorDistances(definition.distance)
    match definition.index_type:
        case "hnsw":
            vector_index_config = Configure.VectorIndex.hnsw(distance_metric=distance_metric)
        case "flat":
            vector_index_config = Configure.VectorIndex.flat(distance_metric=distance_metric)
        case _:
            raise ValueError(
                f"vector {definition.name!r}: only index types 'hnsw' and 'flat' are supported, "
                f"not {definition.index_type!r}"
            )
    return Configure.Vectors.self_provided(name=definition.name, vector_index_config=vector_index_config)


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
            index_type=vector.vector_index_config.vector_index_type(),
            distance=_value(getattr(vector.vector_index_config, "distance_metric", None)),
        )
        for name, vector in (config.vector_config or {}).items()
    )
    return CollectionDefinition(properties=properties, vectors=vectors)


def _value(item: object) -> str:
    """The plain name of a value of weaviate-client: an enum's value, or the text itself."""
    return str(getattr(item, "value", item))
