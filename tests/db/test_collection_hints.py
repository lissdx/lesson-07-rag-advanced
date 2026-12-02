"""Tests of the hints: what the commands say to run for a collection."""

from rag_advanced.db.collection_hints import (
    differing_collection_note,
    empty_collection_hint,
    incomplete_collection_hint,
    missing_collection_hint,
)

PRODUCTION_COLLECTION_NAME = "NovaOpsChunk"


def test_missing_collection_hint_returns_make_migrate_for_the_production_collection():
    assert missing_collection_hint(PRODUCTION_COLLECTION_NAME, PRODUCTION_COLLECTION_NAME) == "Run: make migrate"


def test_missing_collection_hint_returns_migrate_with_the_name_for_another_collection():
    hint = missing_collection_hint("TestOtherChunk", PRODUCTION_COLLECTION_NAME)
    assert hint == "Run: uv run migrate --weaviate-collection TestOtherChunk"


def test_differing_collection_note_names_the_collection():
    note = differing_collection_note("TestOtherChunk")
    assert note.startswith("The setup does not change a differing collection; what to do is your decision. ")
    assert '"uv run migrate --recreate --weaviate-collection TestOtherChunk", run by hand,' in note
    assert note.endswith("ingest has to run again after it.")


def test_empty_collection_hint_returns_ingest_with_the_name():
    assert empty_collection_hint(PRODUCTION_COLLECTION_NAME) == "Run: uv run ingest --weaviate-collection NovaOpsChunk"


def test_incomplete_collection_hint_returns_ingest_with_the_name_to_run_again():
    assert incomplete_collection_hint("TestOtherChunk") == (
        'The collection may be incomplete; run "uv run ingest --weaviate-collection TestOtherChunk" again.'
    )
