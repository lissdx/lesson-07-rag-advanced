"""Tests of the hints: what the commands say to run for a collection of either kind."""

import pytest

from rag_advanced.db.collection_definition import CollectionKind
from rag_advanced.db.collection_hints import (
    differing_collection_note,
    empty_collection_hint,
    incomplete_collection_hint,
    missing_collection_hint,
    non_empty_collection_hint,
)

PRODUCTION_CHUNK_COLLECTION_NAME = "NovaOpsChunk"
PRODUCTION_SUBJECT_COLLECTION_NAME = "NovaOpsSubject"
NOTE_START = "The setup does not change a differing collection; what to do is your decision. "


@pytest.mark.parametrize(
    ("kind", "collection_name", "production_collection_name", "hint"),
    [
        (CollectionKind.CHUNKS, "NovaOpsChunk", "NovaOpsChunk", "Run: make migrate"),
        (
            CollectionKind.CHUNKS,
            "TestOtherChunk",
            "NovaOpsChunk",
            "Run: uv run migrate chunks --weaviate-collection TestOtherChunk",
        ),
        (CollectionKind.SUBJECTS, "NovaOpsSubject", "NovaOpsSubject", "Run: uv run migrate subjects"),
        (
            CollectionKind.SUBJECTS,
            "TestOtherSubject",
            "NovaOpsSubject",
            "Run: uv run migrate subjects --weaviate-collection TestOtherSubject",
        ),
    ],
)
def test_missing_collection_hint_returns_the_migrate_command_of_the_kind(
    kind, collection_name, production_collection_name, hint
):
    assert missing_collection_hint(kind, collection_name, production_collection_name) == hint


@pytest.mark.parametrize("collection_name", ["NovaOpsChunk", "TestOtherChunk"])
def test_differing_collection_note_of_a_chunk_collection_names_its_recreate_and_ingest_chunks(collection_name):
    assert differing_collection_note(CollectionKind.CHUNKS, collection_name) == (
        f'{NOTE_START}"uv run migrate chunks --recreate --weaviate-collection {collection_name}", run by hand, '
        "deletes the collection with all its chunks and creates it anew, empty; "
        f'"uv run ingest chunks --weaviate-collection {collection_name}" fills it again.'
    )


@pytest.mark.parametrize("collection_name", ["NovaOpsSubject", "TestOtherSubject"])
def test_differing_collection_note_of_a_subject_collection_names_its_recreate_and_ingest_subjects(collection_name):
    assert differing_collection_note(CollectionKind.SUBJECTS, collection_name) == (
        f'{NOTE_START}"uv run migrate subjects --recreate --weaviate-collection {collection_name}", run by hand, '
        "deletes the collection with all its subjects and creates it anew, empty; "
        f'"uv run ingest subjects --weaviate-collection {collection_name}" fills it again.'
    )


@pytest.mark.parametrize("collection_name", ["NovaOpsChunk", "TestOtherChunk"])
def test_empty_collection_hint_of_a_chunk_collection_returns_ingest_chunks_with_the_name(collection_name):
    assert empty_collection_hint(CollectionKind.CHUNKS, collection_name) == (
        f"Run: uv run ingest chunks --weaviate-collection {collection_name}"
    )


@pytest.mark.parametrize("collection_name", ["NovaOpsSubject", "TestOtherSubject"])
def test_empty_collection_hint_of_a_subject_collection_returns_ingest_subjects_with_the_name(collection_name):
    assert empty_collection_hint(CollectionKind.SUBJECTS, collection_name) == (
        f"Run: uv run ingest subjects --weaviate-collection {collection_name}"
    )


@pytest.mark.parametrize("collection_name", ["NovaOpsChunk", "TestOtherChunk"])
def test_non_empty_collection_hint_of_a_chunk_collection_returns_the_refill(collection_name):
    assert non_empty_collection_hint(CollectionKind.CHUNKS, collection_name) == (
        f'Run "uv run migrate chunks --recreate --weaviate-collection {collection_name}" first, '
        f'then "uv run ingest chunks --weaviate-collection {collection_name}".'
    )


@pytest.mark.parametrize("collection_name", ["NovaOpsSubject", "TestOtherSubject"])
def test_non_empty_collection_hint_of_a_subject_collection_returns_the_refill(collection_name):
    assert non_empty_collection_hint(CollectionKind.SUBJECTS, collection_name) == (
        f'Run "uv run migrate subjects --recreate --weaviate-collection {collection_name}" first, '
        f'then "uv run ingest subjects --weaviate-collection {collection_name}".'
    )


@pytest.mark.parametrize("collection_name", ["NovaOpsChunk", "TestOtherChunk"])
def test_incomplete_collection_hint_of_a_chunk_collection_returns_the_refill(collection_name):
    assert incomplete_collection_hint(CollectionKind.CHUNKS, collection_name) == (
        f'The collection may be incomplete; run "uv run migrate chunks --recreate --weaviate-collection '
        f'{collection_name}" first, then "uv run ingest chunks --weaviate-collection {collection_name}".'
    )


@pytest.mark.parametrize("collection_name", ["NovaOpsSubject", "TestOtherSubject"])
def test_incomplete_collection_hint_of_a_subject_collection_returns_the_refill(collection_name):
    assert incomplete_collection_hint(CollectionKind.SUBJECTS, collection_name) == (
        f'The collection may be incomplete; run "uv run migrate subjects --recreate --weaviate-collection '
        f'{collection_name}" first, then "uv run ingest subjects --weaviate-collection {collection_name}".'
    )
