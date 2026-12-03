"""Tests of WeaviateDatabase against the local Weaviate of make setup: the subject definition as Weaviate holds it.

Every test carries the marker weaviate, which `uv run pytest` leaves out; run
them with `uv run pytest -m weaviate`. They work on a subject collection of
their own, the subject collection of settings.toml with "Test" in front, and
never touch a collection of settings.toml. They call no model and write no
subject: the collection is created empty, checked and deleted.
"""

from collections.abc import Iterator
from pathlib import Path

import pytest

from rag_advanced.db.collection_definition import CollectionKind, CollectionStateKind, collection_name_of
from rag_advanced.db.weaviate_database import WeaviateDatabase
from rag_advanced.settings import Weaviate, load_settings

pytestmark = pytest.mark.weaviate

REPOSITORY_ROOT = Path(__file__).parents[2]
TEST_COLLECTION_PREFIX = "Test"


@pytest.fixture
def test_weaviate_settings() -> Weaviate:
    """[weaviate] of settings.toml with the test subject collection under both kinds, so that one collection can be
    checked against either definition."""
    settings_weaviate = load_settings(REPOSITORY_ROOT).weaviate
    production_names = {collection_name_of(settings_weaviate, kind) for kind in CollectionKind}
    test_collection_name = TEST_COLLECTION_PREFIX + collection_name_of(settings_weaviate, CollectionKind.SUBJECTS)
    # The guard: a test never writes to a collection of settings.toml.
    if test_collection_name in production_names:
        pytest.fail(f"the test collection is a collection of settings.toml, {test_collection_name}")
    collections = {kind.value: test_collection_name for kind in CollectionKind}
    return Weaviate(**{**settings_weaviate.model_dump(), "collections": collections})


@pytest.fixture
def test_subject_database(test_weaviate_settings) -> Iterator[WeaviateDatabase]:
    """An opened WeaviateDatabase on a test subject collection created anew from the definition, deleted at the end."""
    with WeaviateDatabase(test_weaviate_settings, CollectionKind.SUBJECTS) as database:
        if database.check_collection().kind is not CollectionStateKind.MISSING:
            database.delete_collection()  # left by a run before
        database.create_collection()
        try:
            yield database
        finally:
            database.delete_collection()


def test_weaviate_database_test_subject_collection_is_not_a_collection_of_settings(test_weaviate_settings):
    assert collection_name_of(test_weaviate_settings, CollectionKind.SUBJECTS) == "TestNovaOpsSubject"


def test_weaviate_database_check_collection_returns_matching_for_a_created_subject_collection(test_subject_database):
    state = test_subject_database.check_collection()
    assert state.kind is CollectionStateKind.MATCHING, state.message


def test_weaviate_database_check_collection_returns_differing_for_a_subject_collection_checked_as_chunks(
    test_subject_database, test_weaviate_settings
):
    with WeaviateDatabase(test_weaviate_settings, CollectionKind.CHUNKS) as chunk_database:
        state = chunk_database.check_collection()
    assert state.kind is CollectionStateKind.DIFFERING
    assert "vector 'default' is missing" in state.differences
    assert "vector 'subject' is not in the definition" in state.differences
