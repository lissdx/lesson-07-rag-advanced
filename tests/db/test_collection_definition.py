"""Tests of the collection definition, the collection state and their comparison."""

from dataclasses import fields, replace

import pytest

from rag_advanced.db.collection_definition import (
    CHUNK_COLLECTION_DEFINITION,
    Audience,
    ChunkRecord,
    CollectionDefinition,
    CollectionState,
    CollectionStateKind,
    FoundChunk,
    PropertyDefinition,
    VectorDefinition,
    compare_collection,
)

COLLECTION_NAME = "NovaOpsChunk"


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


def test_chunk_collection_definition_holds_one_vector_without_a_vectorizer():
    assert CHUNK_COLLECTION_DEFINITION.vectors == (VectorDefinition("default", "none", "cosine"),)


def test_chunk_record_holds_the_property_names_of_the_definition_and_the_vector():
    # A write passes the fields of ChunkRecord as the properties, so a property
    # added to the definition without the record, or the other way round, fails here.
    names = [field.name for field in fields(ChunkRecord)]
    assert names == [*(prop.name for prop in CHUNK_COLLECTION_DEFINITION.properties), "vector"]


def test_found_chunk_holds_its_id_its_rank_and_the_property_names_of_the_definition():
    # A search builds FoundChunk from the properties by name, so a property added
    # to the definition without FoundChunk, or the other way round, fails here.
    names = [field.name for field in fields(FoundChunk)]
    assert names == ["chunk_id", "rank", *(prop.name for prop in CHUNK_COLLECTION_DEFINITION.properties)]


def test_audience_holds_all_and_manager():
    assert [audience.value for audience in Audience] == ["all", "manager"]


def test_compare_collection_returns_missing_for_no_collection():
    state = compare_collection(COLLECTION_NAME, None)
    assert state == CollectionState(COLLECTION_NAME, CollectionStateKind.MISSING, ())


def test_compare_collection_returns_matching_for_the_definition():
    state = compare_collection(COLLECTION_NAME, CHUNK_COLLECTION_DEFINITION)
    assert state == CollectionState(COLLECTION_NAME, CollectionStateKind.MATCHING, ())


def test_compare_collection_returns_differing_for_a_missing_property():
    state = compare_collection(COLLECTION_NAME, without_property(CHUNK_COLLECTION_DEFINITION, "subjects"))
    assert state.kind is CollectionStateKind.DIFFERING
    assert state.differences == ("property 'subjects' is missing",)


def test_compare_collection_returns_differing_for_an_extra_property():
    state = compare_collection(COLLECTION_NAME, with_extra_property(CHUNK_COLLECTION_DEFINITION, "title"))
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
    state = compare_collection(COLLECTION_NAME, with_property_changed(name, **changes))
    assert state.kind is CollectionStateKind.DIFFERING
    assert state.differences == (line,)


def test_compare_collection_returns_differing_for_a_missing_vector():
    state = compare_collection(COLLECTION_NAME, replace(CHUNK_COLLECTION_DEFINITION, vectors=()))
    assert state.kind is CollectionStateKind.DIFFERING
    assert state.differences == ("vector 'default' is missing",)


def test_compare_collection_returns_differing_for_an_extra_vector():
    extra = VectorDefinition("other", "none", "cosine")
    found = replace(CHUNK_COLLECTION_DEFINITION, vectors=(*CHUNK_COLLECTION_DEFINITION.vectors, extra))
    state = compare_collection(COLLECTION_NAME, found)
    assert state.kind is CollectionStateKind.DIFFERING
    assert state.differences == ("vector 'other' is not in the definition",)


@pytest.mark.parametrize(
    ("changes", "line"),
    [
        ({"distance": "dot"}, "vector 'default': distance is 'dot', the definition has 'cosine'"),
        ({"vectorizer": "text2vec-openai"}, "vector 'default': vectorizer is 'text2vec-openai', the definition has 'none'"),
    ],
)
def test_compare_collection_returns_differing_for_a_changed_vector(changes, line):
    state = compare_collection(COLLECTION_NAME, with_vector_changed(CHUNK_COLLECTION_DEFINITION, **changes))
    assert state.kind is CollectionStateKind.DIFFERING
    assert state.differences == (line,)


def test_compare_collection_returns_differences_in_definition_order_then_extra_names_alphabetically():
    found = with_property_changed("source", tokenization="word")
    found = without_property(found, "subjects")
    found = with_extra_property(found, "zeta")
    found = with_extra_property(found, "alpha")
    found = with_vector_changed(found, distance="dot")
    state = compare_collection(COLLECTION_NAME, found)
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
