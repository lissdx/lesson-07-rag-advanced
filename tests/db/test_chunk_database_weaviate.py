"""Tests of ChunkDatabase against the local Weaviate of make setup.

Every test carries the marker weaviate, which `uv run pytest` leaves out; run
them with `uv run pytest -m weaviate`. They work on a collection of their own,
the chunk collection of settings.toml with "Test" in front, and never touch a
collection of settings.toml. They call no model: the vectors are fixed numbers.
The chunks are read back over Weaviate's REST API with the standard library,
because only the db module imports weaviate-client.
"""

import json
import math
import urllib.request
from collections.abc import Iterator
from datetime import date
from pathlib import Path

import pytest

from rag_advanced.db.chunk_database import ChunkDatabase, ChunkFilter, ChunksRefusedError, RecencyRange
from rag_advanced.db.collection_definition import (
    Audience,
    ChunkRecord,
    CollectionKind,
    CollectionStateKind,
    collection_name_of,
)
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
        f"?class={collection_name_of(weaviate_settings, CollectionKind.CHUNKS)}&include=vector&limit=100"
    )
    with urllib.request.urlopen(url, timeout=10) as response:
        return json.load(response).get("objects") or []


@pytest.fixture
def test_weaviate_settings() -> Weaviate:
    settings_weaviate = load_settings(REPOSITORY_ROOT).weaviate
    production_names = {collection_name_of(settings_weaviate, kind) for kind in CollectionKind}
    test_collection_name = TEST_COLLECTION_PREFIX + collection_name_of(settings_weaviate, CollectionKind.CHUNKS)
    collections = {**settings_weaviate.collections.model_dump(), CollectionKind.CHUNKS.value: test_collection_name}
    test_settings = Weaviate(**{**settings_weaviate.model_dump(), "collections": collections})
    # The guard: a test never writes to a collection of settings.toml.
    if test_collection_name in production_names:
        pytest.fail(f"the test collection is a collection of settings.toml, {test_collection_name}")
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
    assert collection_name_of(test_weaviate_settings, CollectionKind.CHUNKS) == "TestNovaOpsChunk"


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


# --- Searches (stage 3) ----------------------------------------------------------
# Under cosine distance every vector of one constant value points the same way, so
# the search chunks get vectors at an angle in the plane of the first two elements:
# the smaller the angle to the query vector, the nearer the chunk.


def direction_vector(degrees: float, size: int = VECTOR_SIZE) -> tuple[float, ...]:
    angle = math.radians(degrees)
    return (math.cos(angle), math.sin(angle)) + (0.0,) * (size - 2)


def search_record(source: str, text: str, degrees: float, last_updated: date, subjects: tuple[str, ...]) -> ChunkRecord:
    corpus = source.split("/")[0]
    audience = Audience.MANAGER if corpus == "manager_playbook" else Audience.ALL
    return ChunkRecord(
        text=text,
        source=source,
        corpus=corpus,
        audience=audience,
        last_updated=last_updated,
        subjects=subjects,
        vector=direction_vector(degrees),
    )


SEARCH_CHUNKS = (
    search_record(
        "manager_playbook/promotion.md",
        "Promotion cycles run twice per year.",
        0,
        date(2024, 8, 5),
        ("careers_titles_and_promotions", "performance_and_feedback"),
    ),
    search_record(
        "handbook/titles-for-ops.md",
        "An O4 makes sure the decision exists after the meeting.",
        30,
        date(2026, 2, 1),
        ("careers_titles_and_promotions",),
    ),
    search_record("handbook/severance.md", "Severance depends on tenure.", 60, date(2024, 1, 29), ("severance_and_termination",)),
    search_record(
        "handbook/benefits-and-perks.md",
        "Benefits start on the first day.",
        80,
        date(2025, 3, 7),
        ("pay_and_benefits", "time_off_and_leave"),
    ),
)
QUERY_VECTOR = direction_vector(0)
BOTH_GROUPS = (Audience.ALL, Audience.MANAGER)


def every_group_filter(**changes) -> ChunkFilter:
    return ChunkFilter(**{"groups": BOTH_GROUPS, "subjects": (), "recency_range": None, **changes})


@pytest.fixture
def search_database(test_database) -> ChunkDatabase:
    test_database.replace_chunks(SEARCH_CHUNKS)
    return test_database


def sources_of(found_chunks) -> list[str]:
    return [chunk.source for chunk in found_chunks]


def test_chunk_database_search_by_vector_returns_the_nearest_chunk_first(search_database):
    found = search_database.search_by_vector(QUERY_VECTOR, every_group_filter(), limit=10)
    assert sources_of(found) == [chunk.source for chunk in SEARCH_CHUNKS]
    assert [chunk.rank for chunk in found] == [1, 2, 3, 4]
    first = found[0]
    assert first.chunk_id
    assert (first.text, first.corpus, first.audience) == (SEARCH_CHUNKS[0].text, "manager_playbook", Audience.MANAGER)
    assert (first.last_updated, first.subjects) == (date(2024, 8, 5), SEARCH_CHUNKS[0].subjects)


def test_chunk_database_search_by_vector_with_the_group_all_finds_no_manager_chunk_even_the_nearest(search_database):
    found = search_database.search_by_vector(QUERY_VECTOR, every_group_filter(groups=(Audience.ALL,)), limit=10)
    assert sources_of(found) == ["handbook/titles-for-ops.md", "handbook/severance.md", "handbook/benefits-and-perks.md"]
    assert {chunk.audience for chunk in found} == {Audience.ALL}


def test_chunk_database_search_by_vector_with_both_groups_finds_both(search_database):
    found = search_database.search_by_vector(QUERY_VECTOR, every_group_filter(), limit=10)
    assert {chunk.audience for chunk in found} == {Audience.ALL, Audience.MANAGER}


def test_chunk_database_search_by_vector_with_no_group_finds_none(search_database):
    assert search_database.search_by_vector(QUERY_VECTOR, every_group_filter(groups=()), limit=10) == []


def test_chunk_database_search_by_vector_finds_the_chunks_that_hold_any_of_the_subjects(search_database):
    chunk_filter = every_group_filter(subjects=("severance_and_termination", "pay_and_benefits"))
    found = search_database.search_by_vector(QUERY_VECTOR, chunk_filter, limit=10)
    assert sources_of(found) == ["handbook/severance.md", "handbook/benefits-and-perks.md"]


@pytest.mark.parametrize(
    ("recency_range", "sources"),
    [
        (RecencyRange(date(2025, 1, 1), None), ["handbook/titles-for-ops.md", "handbook/benefits-and-perks.md"]),
        (RecencyRange(None, date(2024, 8, 5)), ["manager_playbook/promotion.md", "handbook/severance.md"]),
        (
            RecencyRange(date(2024, 1, 29), date(2025, 3, 7)),
            ["manager_playbook/promotion.md", "handbook/severance.md", "handbook/benefits-and-perks.md"],
        ),
        (RecencyRange(date(2025, 1, 1), date(2024, 1, 1)), []),
    ],
    ids=["from-alone", "to-alone-end-included", "both-ends-included", "from-later-than-to"],
)
def test_chunk_database_search_by_vector_finds_the_chunks_in_the_recency_range(search_database, recency_range, sources):
    found = search_database.search_by_vector(QUERY_VECTOR, every_group_filter(recency_range=recency_range), limit=10)
    assert sources_of(found) == sources


def test_chunk_database_search_by_keywords_finds_a_chunk_by_an_exact_term(search_database):
    found = search_database.search_by_keywords("O4", every_group_filter(), limit=10)
    assert sources_of(found)[:1] == ["handbook/titles-for-ops.md"]
    assert found[0].rank == 1


def test_chunk_database_search_by_keywords_carries_the_access_filter(search_database):
    found = search_database.search_by_keywords("Promotion", every_group_filter(groups=(Audience.ALL,)), limit=10)
    assert "manager_playbook/promotion.md" not in sources_of(found)
