"""Tests of the collection definition, the collection state and their comparison."""

from dataclasses import fields, replace
from pathlib import Path

import pytest

from rag_advanced.db.collection_definition import (
    CHUNK_COLLECTION_DEFINITION,
    SUBJECT_COLLECTION_DEFINITION,
    Audience,
    ChunkRecord,
    CollectionDefinition,
    CollectionKind,
    CollectionState,
    CollectionStateKind,
    FoundChunk,
    PropertyDefinition,
    SubjectRecord,
    VectorDefinition,
    collection_definition_of,
    collection_name_of,
    collection_parameter_name,
    compare_collection,
)
from rag_advanced.settings import Weaviate, WeaviateCollections, apply_parameters, load_settings

REPOSITORY_ROOT = Path(__file__).parents[2]
COLLECTION_NAME = "NovaOpsChunk"
WEAVIATE_SETTINGS = Weaviate(
    host="127.0.0.1",
    http_port=8080,
    grpc_port=50051,
    collections=WeaviateCollections(chunks="NovaOpsChunk", subjects="NovaOpsSubject"),
)


def with_property_changed(name: str, **changes) -> CollectionDefinition:
    """The chunk definition with one property changed."""
    properties = tuple(
        replace(prop, **changes) if prop.name == name else prop for prop in CHUNK_COLLECTION_DEFINITION.properties
    )
    return replace(CHUNK_COLLECTION_DEFINITION, properties=properties)


def without_property(definition: CollectionDefinition, name: str) -> CollectionDefinition:
    return replace(definition, properties=tuple(prop for prop in definition.properties if prop.name != name))


def with_extra_property(definition: CollectionDefinition, name: str) -> CollectionDefinition:
    extra = PropertyDefinition(name, "text", "word", False, True, False)
    return replace(definition, properties=(*definition.properties, extra))


def with_vector_changed(definition: CollectionDefinition, **changes) -> CollectionDefinition:
    return replace(definition, vectors=tuple(replace(vector, **changes) for vector in definition.vectors))


@pytest.mark.parametrize(
    "expected",
    [
        PropertyDefinition("text", "text", "word", False, True, False),
        PropertyDefinition("source", "text", "field", True, False, False),
        PropertyDefinition("corpus", "text", "field", True, False, False),
        PropertyDefinition("audience", "text", "field", True, False, False),
        PropertyDefinition("last_updated", "date", None, True, False, True),
        PropertyDefinition("subjects", "text[]", "field", True, False, False),
    ],
)
def test_chunk_collection_definition_holds_the_property(expected):
    assert expected in CHUNK_COLLECTION_DEFINITION.properties


def test_chunk_collection_definition_holds_only_the_six_properties_in_order():
    names = [prop.name for prop in CHUNK_COLLECTION_DEFINITION.properties]
    assert names == ["text", "source", "corpus", "audience", "last_updated", "subjects"]


def test_chunk_collection_definition_holds_one_vector_without_a_vectorizer_in_an_hnsw_index():
    assert CHUNK_COLLECTION_DEFINITION.vectors == (VectorDefinition("default", "none", "hnsw", "cosine"),)


@pytest.mark.parametrize(
    "expected",
    [
        PropertyDefinition("name", "text", "field", True, True, False),
        PropertyDefinition("description", "text", "word", True, True, False),
    ],
)
def test_subject_collection_definition_holds_the_property(expected):
    assert expected in SUBJECT_COLLECTION_DEFINITION.properties


def test_subject_collection_definition_holds_only_the_two_properties_in_order():
    names = [prop.name for prop in SUBJECT_COLLECTION_DEFINITION.properties]
    assert names == ["name", "description"]


def test_subject_collection_definition_holds_one_vector_without_a_vectorizer_in_a_flat_index():
    assert SUBJECT_COLLECTION_DEFINITION.vectors == (VectorDefinition("subject", "none", "flat", "cosine"),)


@pytest.mark.parametrize(
    ("kind", "definition"),
    [
        (CollectionKind.CHUNKS, CHUNK_COLLECTION_DEFINITION),
        (CollectionKind.SUBJECTS, SUBJECT_COLLECTION_DEFINITION),
    ],
)
def test_collection_definition_of_returns_the_definition_of_the_kind(kind, definition):
    assert collection_definition_of(kind) is definition


@pytest.mark.parametrize("definition", [CHUNK_COLLECTION_DEFINITION, SUBJECT_COLLECTION_DEFINITION])
def test_compare_collection_returns_matching_for_each_definition_against_itself(definition):
    state = compare_collection(COLLECTION_NAME, definition, definition)
    assert state.kind is CollectionStateKind.MATCHING


@pytest.mark.parametrize(
    ("definition", "found"),
    [
        (CHUNK_COLLECTION_DEFINITION, SUBJECT_COLLECTION_DEFINITION),
        (SUBJECT_COLLECTION_DEFINITION, CHUNK_COLLECTION_DEFINITION),
    ],
)
def test_compare_collection_returns_differing_for_a_collection_of_the_other_kind(definition, found):
    state = compare_collection(COLLECTION_NAME, definition, found)
    assert state.kind is CollectionStateKind.DIFFERING
    assert state.differences


def test_compare_collection_returns_differing_for_a_subject_vector_in_an_hnsw_index():
    found = with_vector_changed(SUBJECT_COLLECTION_DEFINITION, index_type="hnsw")
    state = compare_collection(COLLECTION_NAME, SUBJECT_COLLECTION_DEFINITION, found)
    assert state.kind is CollectionStateKind.DIFFERING
    assert state.differences == ("vector 'subject': index_type is 'hnsw', the definition has 'flat'",)


def test_chunk_record_holds_the_property_names_of_the_definition_and_the_vector():
    # A write passes the fields of ChunkRecord as the properties, so a property
    # added to the definition without the record, or the other way round, fails here.
    names = [field.name for field in fields(ChunkRecord)]
    assert names == [*(prop.name for prop in CHUNK_COLLECTION_DEFINITION.properties), "vector"]


def test_subject_record_holds_the_property_names_of_the_subject_definition_and_the_vector():
    # A write passes the fields of SubjectRecord as the properties, so a property
    # added to the subject definition without the record, or the other way round, fails here.
    names = [field.name for field in fields(SubjectRecord)]
    assert names == [*(prop.name for prop in SUBJECT_COLLECTION_DEFINITION.properties), "vector"]


def test_found_chunk_holds_its_id_its_rank_and_the_property_names_of_the_definition():
    # A search builds FoundChunk from the properties by name, so a property added
    # to the definition without FoundChunk, or the other way round, fails here.
    names = [field.name for field in fields(FoundChunk)]
    assert names == ["chunk_id", "rank", *(prop.name for prop in CHUNK_COLLECTION_DEFINITION.properties)]


def test_audience_holds_all_and_manager():
    assert [audience.value for audience in Audience] == ["all", "manager"]


def test_collection_kind_holds_chunks_and_subjects():
    assert [kind.value for kind in CollectionKind] == ["chunks", "subjects"]


def test_collection_kind_values_are_the_keys_of_weaviate_collections():
    # A kind added without its key in [weaviate.collections], or the other way round, fails here.
    assert [kind.value for kind in CollectionKind] == list(WeaviateCollections.model_fields)


@pytest.mark.parametrize(
    ("kind", "collection_name"),
    [(CollectionKind.CHUNKS, "NovaOpsChunk"), (CollectionKind.SUBJECTS, "NovaOpsSubject")],
)
def test_collection_name_of_returns_the_name_of_the_kind(kind, collection_name):
    assert collection_name_of(WEAVIATE_SETTINGS, kind) == collection_name


@pytest.mark.parametrize(
    ("kind", "parameter_name"),
    [
        (CollectionKind.CHUNKS, "weaviate_collections_chunks"),
        (CollectionKind.SUBJECTS, "weaviate_collections_subjects"),
    ],
)
def test_collection_parameter_name_returns_the_shared_parameter_of_the_kind(kind, parameter_name):
    assert collection_parameter_name(kind) == parameter_name


@pytest.mark.parametrize("kind", list(CollectionKind))
def test_collection_parameter_name_sets_the_name_of_its_kind_only(kind):
    settings = load_settings(REPOSITORY_ROOT)
    applied = apply_parameters(settings, "migrate", {collection_parameter_name(kind): "TestOtherCollection"})
    for other_kind in CollectionKind:
        expected = "TestOtherCollection" if other_kind is kind else collection_name_of(settings.weaviate, other_kind)
        assert collection_name_of(applied.weaviate, other_kind) == expected


def test_compare_collection_returns_missing_for_no_collection():
    state = compare_collection(COLLECTION_NAME, CHUNK_COLLECTION_DEFINITION,None)
    assert state == CollectionState(COLLECTION_NAME, CollectionStateKind.MISSING, ())


def test_compare_collection_returns_matching_for_the_definition():
    state = compare_collection(COLLECTION_NAME, CHUNK_COLLECTION_DEFINITION,CHUNK_COLLECTION_DEFINITION)
    assert state == CollectionState(COLLECTION_NAME, CollectionStateKind.MATCHING, ())


def test_compare_collection_returns_differing_for_a_missing_property():
    state = compare_collection(COLLECTION_NAME, CHUNK_COLLECTION_DEFINITION,without_property(CHUNK_COLLECTION_DEFINITION, "subjects"))
    assert state.kind is CollectionStateKind.DIFFERING
    assert state.differences == ("property 'subjects' is missing",)


def test_compare_collection_returns_differing_for_an_extra_property():
    state = compare_collection(COLLECTION_NAME, CHUNK_COLLECTION_DEFINITION,with_extra_property(CHUNK_COLLECTION_DEFINITION, "title"))
    assert state.kind is CollectionStateKind.DIFFERING
    assert state.differences == ("property 'title' is not in the definition",)


@pytest.mark.parametrize(
    ("name", "changes", "line"),
    [
        ("text", {"data_type": "text[]"}, "property 'text': data_type is 'text[]', the definition has 'text'"),
        ("source", {"tokenization": "word"}, "property 'source': tokenization is 'word', the definition has 'field'"),
        ("audience", {"filterable": False}, "property 'audience': filterable is False, the definition has True"),
        ("text", {"searchable": False}, "property 'text': searchable is False, the definition has True"),
        (
            "last_updated",
            {"range_filterable": False},
            "property 'last_updated': range_filterable is False, the definition has True",
        ),
    ],
)
def test_compare_collection_returns_differing_for_a_changed_property(name, changes, line):
    state = compare_collection(COLLECTION_NAME, CHUNK_COLLECTION_DEFINITION,with_property_changed(name, **changes))
    assert state.kind is CollectionStateKind.DIFFERING
    assert state.differences == (line,)


def test_compare_collection_returns_differing_for_a_missing_vector():
    state = compare_collection(COLLECTION_NAME, CHUNK_COLLECTION_DEFINITION,replace(CHUNK_COLLECTION_DEFINITION, vectors=()))
    assert state.kind is CollectionStateKind.DIFFERING
    assert state.differences == ("vector 'default' is missing",)


def test_compare_collection_returns_differing_for_an_extra_vector():
    extra = VectorDefinition("other", "none", "hnsw", "cosine")
    found = replace(CHUNK_COLLECTION_DEFINITION, vectors=(*CHUNK_COLLECTION_DEFINITION.vectors, extra))
    state = compare_collection(COLLECTION_NAME, CHUNK_COLLECTION_DEFINITION,found)
    assert state.kind is CollectionStateKind.DIFFERING
    assert state.differences == ("vector 'other' is not in the definition",)


@pytest.mark.parametrize(
    ("changes", "line"),
    [
        ({"distance": "dot"}, "vector 'default': distance is 'dot', the definition has 'cosine'"),
        ({"index_type": "flat"}, "vector 'default': index_type is 'flat', the definition has 'hnsw'"),
        ({"vectorizer": "text2vec-openai"}, "vector 'default': vectorizer is 'text2vec-openai', the definition has 'none'"),
    ],
)
def test_compare_collection_returns_differing_for_a_changed_vector(changes, line):
    state = compare_collection(COLLECTION_NAME, CHUNK_COLLECTION_DEFINITION,with_vector_changed(CHUNK_COLLECTION_DEFINITION, **changes))
    assert state.kind is CollectionStateKind.DIFFERING
    assert state.differences == (line,)


def test_compare_collection_returns_differences_in_definition_order_then_extra_names_alphabetically():
    found = with_property_changed("source", tokenization="word")
    found = without_property(found, "subjects")
    found = with_extra_property(found, "zeta")
    found = with_extra_property(found, "alpha")
    found = with_vector_changed(found, distance="dot")
    state = compare_collection(COLLECTION_NAME, CHUNK_COLLECTION_DEFINITION,found)
    assert state.differences == (
        "property 'source': tokenization is 'word', the definition has 'field'",
        "property 'subjects' is missing",
        "property 'alpha' is not in the definition",
        "property 'zeta' is not in the definition",
        "vector 'default': distance is 'dot', the definition has 'cosine'",
    )


def test_collection_state_message_names_a_missing_collection():
    state = CollectionState(COLLECTION_NAME, CollectionStateKind.MISSING, ())
    assert state.message == "collection NovaOpsChunk is missing"


def test_collection_state_message_names_a_matching_collection():
    state = CollectionState(COLLECTION_NAME, CollectionStateKind.MATCHING, ())
    assert state.message == "collection NovaOpsChunk matches the definition"


def test_collection_state_message_lists_each_difference():
    differences = ("property 'subjects' is missing", "property 'title' is not in the definition")
    state = CollectionState(COLLECTION_NAME, CollectionStateKind.DIFFERING, differences)
    assert state.message == (
        "collection NovaOpsChunk differs from the definition:\n"
        "  - property 'subjects' is missing\n"
        "  - property 'title' is not in the definition"
    )
