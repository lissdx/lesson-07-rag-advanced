"""Tests of the hints: what the commands say to run for a collection of either kind."""

import pytest

from rag_advanced.db.collection_definition import CollectionKind
from rag_advanced.db.collection_hints import (
    differing_collection_note,
    empty_collection_hint,
    incomplete_collection_hint,
    missing_collection_hint,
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
def test_differing_collection_note_of_a_chunk_collection_names_its_recreate_and_ingest(collection_name):
    assert differing_collection_note(CollectionKind.CHUNKS, collection_name) == (
        f'{NOTE_START}"uv run migrate chunks --recreate --weaviate-collection {collection_name}", run by hand, '
        "deletes the collection with all its chunks and creates it anew; ingest has to run again after it."
    )


@pytest.mark.parametrize("collection_name", ["NovaOpsSubject", "TestOtherSubject"])
def test_differing_collection_note_of_a_subject_collection_names_its_recreate_and_no_ingest(collection_name):
    note = differing_collection_note(CollectionKind.SUBJECTS, collection_name)
    assert note == (
        f'{NOTE_START}"uv run migrate subjects --recreate --weaviate-collection {collection_name}", run by hand, '
        "deletes the collection with all its subjects and creates it anew, empty."
    )
    assert "ingest" not in note


def test_empty_collection_hint_returns_ingest_with_the_name():
    assert empty_collection_hint(PRODUCTION_CHUNK_COLLECTION_NAME) == (
        "Run: uv run ingest --weaviate-collection NovaOpsChunk"
    )


def test_incomplete_collection_hint_returns_ingest_with_the_name_to_run_again():
    assert incomplete_collection_hint("TestOtherChunk") == (
        'The collection may be incomplete; run "uv run ingest --weaviate-collection TestOtherChunk" again.'
    )
