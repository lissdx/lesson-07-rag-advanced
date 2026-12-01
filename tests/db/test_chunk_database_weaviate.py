"""Tests of ChunkDatabase against the local Weaviate of make setup.

Every test carries the marker weaviate, which `uv run pytest` leaves out; run
them with `uv run pytest -m weaviate`. They work on a collection of their own,
the collection of settings.toml with "Test" in front, and never touch the
collection of settings.toml. They call no model: the vectors are fixed numbers.
The chunks are read back over Weaviate's REST API with the standard library,
because only the db module imports weaviate-client.
"""

import json
import urllib.request
from collections.abc import Iterator
from datetime import date
from pathlib import Path

import pytest

from rag_advanced.db.chunk_database import ChunkDatabase, ChunksRefusedError
from rag_advanced.db.collection_definition import Audience, ChunkRecord, CollectionStateKind
from rag_advanced.settings import Weaviate, load_settings

pytestmark = pytest.mark.weaviate

REPOSITORY_ROOT = Path(__file__).parents[2]
TEST_COLLECTION_PREFIX = "Test"
VECTOR_SIZE = 3072  # the dimension of text-embedding-3-large


def fixed_vector(value: float, size: int = VECTOR_SIZE) -> tuple[float, ...]:
    """A vector whose every element is `value`, exact as a 4-byte float."""
    return (value,) * size


def chunk_record(source: str, text: str, value: float, size: int = VECTOR_SIZE) -> ChunkRecord:
    corpus = source.split("/")[0]
    audience = Audience.MANAGER if corpus == "manager_playbook" else Audience.ALL
    return ChunkRecord(
        text=text,
        source=source,
        corpus=corpus,
        audience=audience,
        last_updated=date(2024, 8, 5),
        subjects=("careers_titles_and_promotions", "performance_and_feedback"),
        vector=fixed_vector(value, size),
    )


THREE_CHUNKS = (
    chunk_record("manager_playbook/promotion.md", "Promotion cycles run twice per year.", 0.25),
    chunk_record("handbook/making-a-career.md", "Levels describe the scope of a role.", 0.5),
    chunk_record("handbook/making-a-career.md", "A promotion follows calibration.", 0.75),
)
TWO_CHUNKS = (
    chunk_record("handbook/severance.md", "Severance depends on tenure.", 0.125),
    chunk_record("handbook/benefits-and-perks.md", "Benefits start on the first day.", 0.375),
)


def read_objects(weaviate_settings: Weaviate) -> list[dict]:
    """The objects of the collection with their properties and vectors, over REST."""
    url = (
        f"http://{weaviate_settings.host}:{weaviate_settings.http_port}/v1/objects"
        f"?class={weaviate_settings.collection}&include=vector&limit=100"
    )
    with urllib.request.urlopen(url, timeout=10) as response:
        return json.load(response).get("objects") or []


@pytest.fixture
def test_weaviate_settings() -> Weaviate:
    settings_weaviate = load_settings(REPOSITORY_ROOT).weaviate
    test_settings = Weaviate(
        **{**settings_weaviate.model_dump(), "collection": TEST_COLLECTION_PREFIX + settings_weaviate.collection}
    )
    # The guard: a test never writes to the collection of settings.toml.
    if test_settings.collection == settings_weaviate.collection:
        pytest.fail(f"the test collection is the collection of settings.toml, {settings_weaviate.collection}")
    return test_settings


@pytest.fixture
def test_database(test_weaviate_settings) -> Iterator[ChunkDatabase]:
    """An opened ChunkDatabase on a test collection created anew from the definition, deleted at the end."""
    with ChunkDatabase(test_weaviate_settings) as database:
        if database.check_collection().kind is not CollectionStateKind.MISSING:
            database.delete_collection()  # left by a run before
        database.create_collection()
        state = database.check_collection()
        if state.kind is not CollectionStateKind.MATCHING:
            pytest.fail(state.message)
        try:
            yield database
        finally:
            database.delete_collection()


def test_chunk_database_test_collection_is_not_the_collection_of_settings(test_weaviate_settings):
    assert test_weaviate_settings.collection == "TestNovaOpsChunk"


def test_chunk_database_replace_chunks_writes_the_chunks_with_their_properties_and_vectors(
    test_database, test_weaviate_settings
):
    test_database.replace_chunks(THREE_CHUNKS)
    objects = read_objects(test_weaviate_settings)
    found = {item["properties"]["text"]: item for item in objects}
    assert sorted(found) == sorted(chunk.text for chunk in THREE_CHUNKS)
    for chunk in THREE_CHUNKS:
        item = found[chunk.text]
        properties = item["properties"]
        assert properties["source"] == chunk.source
        assert properties["corpus"] == chunk.corpus
        assert properties["audience"] == chunk.audience.value
        assert properties["last_updated"].startswith("2024-08-05T00:00:00")
        assert properties["subjects"] == list(chunk.subjects)
        assert tuple(item["vectors"]["default"]) == chunk.vector


def test_chunk_database_replace_chunks_leaves_only_the_chunks_of_the_last_replacement(
    test_database, test_weaviate_settings
):
    test_database.replace_chunks(THREE_CHUNKS)
    test_database.replace_chunks(TWO_CHUNKS)
    texts = sorted(item["properties"]["text"] for item in read_objects(test_weaviate_settings))
    assert texts == sorted(chunk.text for chunk in TWO_CHUNKS)


def test_chunk_database_count_chunks_returns_the_number_of_chunks(test_database):
    assert test_database.count_chunks() == 0
    test_database.replace_chunks(THREE_CHUNKS)
    assert test_database.count_chunks() == 3
    test_database.replace_chunks(TWO_CHUNKS)
    assert test_database.count_chunks() == 2


def test_chunk_database_check_collection_returns_matching_after_a_write(test_database):
    test_database.replace_chunks(THREE_CHUNKS)
    state = test_database.check_collection()
    assert state.kind is CollectionStateKind.MATCHING, state.message


def test_chunk_database_replace_chunks_raises_chunks_refused_error_for_a_vector_of_another_length(test_database):
    chunks = (*THREE_CHUNKS[:2], chunk_record("handbook/severance.md", "A vector of another length.", 0.5, size=5))
    with pytest.raises(ChunksRefusedError, match="refused 1 of 3 chunks") as caught:
        test_database.replace_chunks(chunks)
    assert caught.value.refused_count == 1
