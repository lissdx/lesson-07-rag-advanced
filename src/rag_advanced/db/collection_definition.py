"""The kinds of collection, their definitions, the collection state and their comparison.

A definition is the one list of a collection's properties and vectors: the
setup creates the collection from it and the collection check compares the
collection with it. Its values are written with Weaviate's own names ("text",
"field", "cosine"), so this module needs no import of weaviate-client; the
database classes turn them into the client's classes.
"""

from dataclasses import dataclass, fields
from datetime import date
from enum import StrEnum

from rag_advanced.settings import Weaviate


class CollectionKind(StrEnum):
    """What a collection holds; the value is the subcommand of migrate and doctor and the key of
    [weaviate.collections] that names the production collection of the kind."""

    CHUNKS = "chunks"
    SUBJECTS = "subjects"


def collection_name_of(weaviate_settings: Weaviate, kind: CollectionKind) -> str:
    """Return the collection of `kind` in these [weaviate] settings: of the file's, the production
    collection; of a run's, the run's collection."""
    return getattr(weaviate_settings.collections, kind)


def collection_parameter_name(kind: CollectionKind) -> str:
    """Return the run parameter that sets the collection of `kind`: the shared parameter of its key."""
    return f"weaviate_collections_{kind}"


@dataclass(frozen=True)
class PropertyDefinition:
    """One property of the collection and how Weaviate indexes it."""

    name: str
    data_type: str  # Weaviate's name: "text", "text[]", "date"
    tokenization: str | None  # "word" or "field"; None for "date"
    filterable: bool
    searchable: bool  # BM25
    range_filterable: bool


@dataclass(frozen=True)
class VectorDefinition:
    """One named vector of the collection."""

    name: str
    vectorizer: str  # "none": the project's code passes the vectors
    index_type: str  # Weaviate's name: "hnsw" or "flat"
    distance: str


@dataclass(frozen=True)
class CollectionDefinition:
    """The properties and the vectors of a collection."""

    properties: tuple[PropertyDefinition, ...]
    vectors: tuple[VectorDefinition, ...]


class CollectionStateKind(StrEnum):
    MISSING = "missing"
    MATCHING = "matching"
    DIFFERING = "differing"


@dataclass(frozen=True)
class CollectionState:
    """What the collection check found: the collection is missing, matches the definition, or differs from it."""

    collection_name: str
    kind: CollectionStateKind
    differences: tuple[str, ...]

    @property
    def message(self) -> str:
        """The state in words; the setup, the doctor and the tests show it as it is."""
        match self.kind:
            case CollectionStateKind.MISSING:
                return f"collection {self.collection_name} is missing"
            case CollectionStateKind.MATCHING:
                return f"collection {self.collection_name} matches the definition"
            case CollectionStateKind.DIFFERING:
                lines = "".join(f"\n  - {difference}" for difference in self.differences)
                return f"collection {self.collection_name} differs from the definition:{lines}"


# One object per chunk. Only `text` is searchable, so BM25 scores the chunk text
# and nothing else; "field" tokenization keeps each metadata value whole, so the
# access, subject and source filters match exact values.
CHUNK_COLLECTION_DEFINITION = CollectionDefinition(
    properties=(
        PropertyDefinition("text", "text", "word", filterable=False, searchable=True, range_filterable=False),
        PropertyDefinition("source", "text", "field", filterable=True, searchable=False, range_filterable=False),
        PropertyDefinition("corpus", "text", "field", filterable=True, searchable=False, range_filterable=False),
        PropertyDefinition("audience", "text", "field", filterable=True, searchable=False, range_filterable=False),
        PropertyDefinition("last_updated", "date", None, filterable=True, searchable=False, range_filterable=True),
        PropertyDefinition("subjects", "text[]", "field", filterable=True, searchable=False, range_filterable=False),
    ),
    # No dimension: Weaviate takes it from the first vector written, so the
    # embedding model is chosen without a change here.
    vectors=(VectorDefinition("default", vectorizer="none", index_type="hnsw", distance="cosine"),),
)

# One object per subject of data/subjects.json, as the NovaOpsSubject of the experiments holds it.
# A flat index compares every subject and keeps no graph; nine objects need no more.
SUBJECT_COLLECTION_DEFINITION = CollectionDefinition(
    properties=(
        PropertyDefinition("name", "text", "field", filterable=True, searchable=True, range_filterable=False),
        PropertyDefinition("description", "text", "word", filterable=True, searchable=True, range_filterable=False),
    ),
    vectors=(VectorDefinition("subject", vectorizer="none", index_type="flat", distance="cosine"),),
)

_COLLECTION_DEFINITIONS = {
    CollectionKind.CHUNKS: CHUNK_COLLECTION_DEFINITION,
    CollectionKind.SUBJECTS: SUBJECT_COLLECTION_DEFINITION,
}


def collection_definition_of(kind: CollectionKind) -> CollectionDefinition:
    """Return the definition of a collection of `kind`."""
    return _COLLECTION_DEFINITIONS[kind]


class Audience(StrEnum):
    """The values of the `audience` property: who may read a chunk."""

    ALL = "all"
    MANAGER = "manager"


@dataclass(frozen=True)
class ChunkRecord:
    """One chunk as the collection holds it: the properties of the definition, in its order, and the vector."""

    text: str
    source: str  # "<corpus>/<file>"
    corpus: str
    audience: Audience
    last_updated: date
    subjects: tuple[str, ...]
    vector: tuple[float, ...]


@dataclass(frozen=True)
class SubjectRecord:
    """One subject as the collection holds it: the properties of the subject definition, in its order, and the vector."""

    name: str
    description: str
    vector: tuple[float, ...]


@dataclass(frozen=True)
class FoundChunk:
    """A chunk as a search found it: its id, its rank, and the properties of the definition, in its order."""

    chunk_id: str  # Weaviate's UUID of the object, as text
    rank: int  # 1 for the first chunk of a result
    text: str
    source: str  # "<corpus>/<file>"
    corpus: str
    audience: Audience
    last_updated: date
    subjects: tuple[str, ...]


@dataclass(frozen=True)
class FoundSubject:
    """A subject as a search of the subject collection found it: its name and its cosine similarity to the vector
    searched with."""

    name: str
    similarity: float  # 1 - the cosine distance Weaviate returns


def compare_collection(
    collection_name: str, definition: CollectionDefinition, found: CollectionDefinition | None
) -> CollectionState:
    """Return the state of a collection against `definition`: `found` is what Weaviate holds, None when it has
    no such collection."""
    if found is None:
        return CollectionState(collection_name, CollectionStateKind.MISSING, ())
    differences = (
        *_differences("property", definition.properties, found.properties),
        *_differences("vector", definition.vectors, found.vectors),
    )
    kind = CollectionStateKind.DIFFERING if differences else CollectionStateKind.MATCHING
    return CollectionState(collection_name, kind, differences)


def _differences(
    item_kind: str,
    expected: tuple[PropertyDefinition, ...] | tuple[VectorDefinition, ...],
    found: tuple[PropertyDefinition, ...] | tuple[VectorDefinition, ...],
) -> list[str]:
    """One line per difference: the definition's items in its order, then the extra items by name."""
    found_by_name = {item.name: item for item in found}
    expected_names = {item.name for item in expected}
    lines = []
    for item in expected:
        actual = found_by_name.get(item.name)
        if actual is None:
            lines.append(f"{item_kind} {item.name!r} is missing")
            continue
        for field in fields(item):
            wanted, got = getattr(item, field.name), getattr(actual, field.name)
            if got != wanted:
                lines.append(f"{item_kind} {item.name!r}: {field.name} is {got!r}, the definition has {wanted!r}")
    for name in sorted(found_by_name.keys() - expected_names):
        lines.append(f"{item_kind} {name!r} is not in the definition")
    return lines
