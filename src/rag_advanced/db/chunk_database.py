"""The one owner of the Weaviate client of the project.

`ChunkDatabase` opens the client with the connection of the settings and holds
the operations on the chunk collection. The client and every other object of
weaviate-client stay inside this module: the operations take and return
values of the project.
"""

from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass, fields
from datetime import UTC, date, datetime
from enum import Enum
from typing import Any, Self

import weaviate
from weaviate.classes.config import Configure, DataType, Property, Tokenization, VectorDistances
from weaviate.classes.data import DataObject
from weaviate.classes.query import Filter
from weaviate.exceptions import (
    WeaviateConnectionError,
    WeaviateGRPCUnavailableError,
    WeaviateInsertManyAllFailedError,
    WeaviateStartUpError,
)
from weaviate.outputs.config import CollectionConfig

from rag_advanced.db.collection_definition import (
    CHUNK_COLLECTION_DEFINITION,
    Audience,
    ChunkRecord,
    CollectionDefinition,
    CollectionState,
    FoundChunk,
    PropertyDefinition,
    VectorDefinition,
    compare_collection,
)
from rag_advanced.settings import Weaviate

# Every chunk has a source, so this filter matches every object of the collection.
_EVERY_CHUNK = Filter.by_property("source").like("*")
# The one vector of the definition, under which a chunk's vector is written.
_VECTOR_NAME = CHUNK_COLLECTION_DEFINITION.vectors[0].name
# The properties BM25 scores: the searchable ones of the definition (the chunk text).
_KEYWORD_PROPERTIES = [prop.name for prop in CHUNK_COLLECTION_DEFINITION.properties if prop.searchable]


@dataclass(frozen=True)
class RecencyRange:
    """Bounds on last_updated, both ends included; None leaves that end open."""

    date_from: date | None
    date_to: date | None


@dataclass(frozen=True)
class ChunkFilter:
    """What a search may find: the groups (required), the subjects and the recency range."""

    groups: tuple[Audience, ...]  # audience is one of them; empty finds nothing
    subjects: tuple[str, ...]  # subjects hold one of them; empty: no subject filter
    recency_range: RecencyRange | None  # None: no recency filter


class DatabaseUnavailableError(Exception):
    """Weaviate did not answer over one protocol."""

    def __init__(self, protocol: str, host: str, port: int, reason: str) -> None:
        super().__init__(f"Weaviate does not answer over {protocol} at {host}:{port}: {reason}")
        self.protocol = protocol  # "REST" or "gRPC"
        self.host = host
        self.port = port


class ChunksRefusedError(Exception):
    """Weaviate refused one or more chunks of a write."""

    def __init__(self, refused_count: int, chunk_count: int, first_reason: str) -> None:
        super().__init__(f"Weaviate refused {refused_count} of {chunk_count} chunks; the first reason: {first_reason}")
        self.refused_count = refused_count
        self.first_reason = first_reason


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

    def replace_chunks(self, chunks: Sequence[ChunkRecord]) -> None:
        """Replace all chunks of the collection with `chunks`; the collection itself stays."""
        client = self._opened_client()
        with self._rest_errors():
            collection = client.collections.use(self._weaviate_settings.collection)
            # Weaviate deletes at most QUERY_MAXIMUM_RESULTS objects per call, so delete until nothing matches.
            while (deleted := collection.data.delete_many(where=_EVERY_CHUNK)).matches > 0:
                if deleted.successful == 0:
                    raise RuntimeError(f"Weaviate matched {deleted.matches} chunks but deleted none")
            if not chunks:
                return
            try:
                result = collection.data.insert_many([_data_object_of(chunk) for chunk in chunks])
            except WeaviateInsertManyAllFailedError as error:
                raise ChunksRefusedError(len(chunks), len(chunks), error.message) from error
            if result.errors:
                first_error = result.errors[min(result.errors)]
                raise ChunksRefusedError(len(result.errors), len(chunks), first_error.message)

    def count_chunks(self) -> int:
        """Return the number of chunks the collection holds."""
        client = self._opened_client()
        with self._rest_errors():
            collection = client.collections.use(self._weaviate_settings.collection)
            return collection.aggregate.over_all(total_count=True).total_count or 0

    def search_by_vector(self, vector: Sequence[float], chunk_filter: ChunkFilter, limit: int) -> list[FoundChunk]:
        """Return up to `limit` chunks that `chunk_filter` lets through, the nearest to `vector` first."""
        if not chunk_filter.groups:
            return []  # no group may read anything: the access filter fails closed
        client = self._opened_client()
        with self._search_errors():
            collection = client.collections.use(self._weaviate_settings.collection)
            result = collection.query.near_vector(
                near_vector=list(vector),
                target_vector=_VECTOR_NAME,
                limit=limit,
                filters=_where(chunk_filter),
            )
        return _found_chunks_of(result.objects)

    def search_by_keywords(self, text: str, chunk_filter: ChunkFilter, limit: int) -> list[FoundChunk]:
        """Return up to `limit` chunks that `chunk_filter` lets through, the best BM25 match of `text` first."""
        if not chunk_filter.groups:
            return []  # no group may read anything: the access filter fails closed
        client = self._opened_client()
        with self._search_errors():
            collection = client.collections.use(self._weaviate_settings.collection)
            result = collection.query.bm25(
                query=text,
                query_properties=_KEYWORD_PROPERTIES,
                limit=limit,
                filters=_where(chunk_filter),
            )
        return _found_chunks_of(result.objects)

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


def _data_object_of(chunk: ChunkRecord) -> DataObject:
    """The object Weaviate stores for a chunk: every field of ChunkRecord but the vector as a property."""
    properties = {
        field.name: _property_value(getattr(chunk, field.name)) for field in fields(chunk) if field.name != "vector"
    }
    return DataObject(properties=properties, vector={_VECTOR_NAME: list(chunk.vector)})


def _property_value(value: object) -> Any:
    """A value of ChunkRecord in the form Weaviate takes: a date as midnight UTC, an enum as its value."""
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, date) and not isinstance(value, datetime):
        return datetime(value.year, value.month, value.day, tzinfo=UTC)
    if isinstance(value, tuple):
        return list(value)
    return value


def _where(chunk_filter: ChunkFilter):
    """The Weaviate filter of a search: the access filter always, the subject and recency filters when given."""
    conditions = [Filter.by_property("audience").contains_any([group.value for group in chunk_filter.groups])]
    if chunk_filter.subjects:
        conditions.append(Filter.by_property("subjects").contains_any(list(chunk_filter.subjects)))
    recency_range = chunk_filter.recency_range
    if recency_range is not None and recency_range.date_from is not None:
        # The bounds take the form ingest writes a date in, midnight UTC, so both ends are included.
        conditions.append(Filter.by_property("last_updated").greater_or_equal(_property_value(recency_range.date_from)))
    if recency_range is not None and recency_range.date_to is not None:
        conditions.append(Filter.by_property("last_updated").less_or_equal(_property_value(recency_range.date_to)))
    return Filter.all_of(conditions)


def _found_chunks_of(objects: Sequence[Any]) -> list[FoundChunk]:
    """The objects of a search result as FoundChunk values, ranked from 1 in the result's order."""
    found = []
    for rank, item in enumerate(objects, start=1):
        properties = item.properties
        found.append(
            FoundChunk(
                chunk_id=str(item.uuid),
                rank=rank,
                text=properties["text"],
                source=properties["source"],
                corpus=properties["corpus"],
                audience=Audience(properties["audience"]),
                last_updated=properties["last_updated"].date(),
                subjects=tuple(properties["subjects"] or ()),
            )
        )
    return found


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
