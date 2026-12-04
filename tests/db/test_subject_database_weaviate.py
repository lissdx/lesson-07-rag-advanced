"""Tests of SubjectDatabase against the local Weaviate of make setup.

Every test carries the marker weaviate, which `uv run pytest` leaves out; run
them with `uv run pytest -m weaviate`. They work on a subject collection of
their own, the subject collection of settings.toml with "Test" in front, and
never touch a collection of settings.toml. They call no model: the vectors are
fixed numbers. The subjects are read back over Weaviate's REST API with the
standard library, because only the db module imports weaviate-client; the id
weaviate-client derives from a name (generate_uuid5) is the UUID version 5 of
the name in the DNS namespace.
"""

import json
import math
import urllib.request
import uuid
from collections.abc import Iterator
from pathlib import Path

import pytest

from rag_advanced.db.collection_definition import (
    CollectionKind,
    CollectionStateKind,
    SubjectRecord,
    collection_name_of,
)
from rag_advanced.db.subject_database import SubjectDatabase
from rag_advanced.settings import Weaviate, load_settings

pytestmark = pytest.mark.weaviate

REPOSITORY_ROOT = Path(__file__).parents[2]
TEST_COLLECTION_PREFIX = "Test"
VECTOR_SIZE = 3072  # the dimension of text-embedding-3-large


def subject_record(name: str, description: str, value: float) -> SubjectRecord:
    return SubjectRecord(name=name, description=description, vector=(value,) * VECTOR_SIZE)


THREE_SUBJECTS = (
    subject_record("pay_and_benefits", "compensation, insurance, retirement, perks, allowances", 0.25),
    subject_record("time_off_and_leave", "vacation, holidays, sabbatical, parental/medical leave", 0.5),
    subject_record("managing_people", "1:1s, manager standards, difficult conversations, boundaries", 0.75),
)


def id_of(name: str) -> str:
    """The id weaviate-client's generate_uuid5 derives from a name, written with the standard library."""
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, name))


def read_objects(weaviate_settings: Weaviate) -> list[dict]:
    """The objects of the subject collection with their ids and properties, over REST."""
    url = (
        f"http://{weaviate_settings.host}:{weaviate_settings.http_port}/v1/objects"
        f"?class={collection_name_of(weaviate_settings, CollectionKind.SUBJECTS)}&limit=100"
    )
    with urllib.request.urlopen(url, timeout=10) as response:
        return json.load(response).get("objects") or []


@pytest.fixture
def test_weaviate_settings() -> Weaviate:
    """[weaviate] of settings.toml with the test subject collection under subjects."""
    settings_weaviate = load_settings(REPOSITORY_ROOT).weaviate
    production_names = {collection_name_of(settings_weaviate, kind) for kind in CollectionKind}
    test_collection_name = TEST_COLLECTION_PREFIX + collection_name_of(settings_weaviate, CollectionKind.SUBJECTS)
    # The guard: a test never writes to a collection of settings.toml.
    if test_collection_name in production_names:
        pytest.fail(f"the test collection is a collection of settings.toml, {test_collection_name}")
    collections = {**settings_weaviate.collections.model_dump(), CollectionKind.SUBJECTS.value: test_collection_name}
    return Weaviate(**{**settings_weaviate.model_dump(), "collections": collections})


@pytest.fixture
def test_subject_database(test_weaviate_settings) -> Iterator[SubjectDatabase]:
    """An opened SubjectDatabase on a test subject collection created anew and empty, deleted at the end."""
    with SubjectDatabase(test_weaviate_settings) as database:
        if database.check_collection().kind is not CollectionStateKind.MISSING:
            database.delete_collection()  # left by a run before
        database.create_collection()
        try:
            yield database
        finally:
            database.delete_collection()


def test_subject_database_test_collection_is_not_a_collection_of_settings(test_weaviate_settings):
    assert collection_name_of(test_weaviate_settings, CollectionKind.SUBJECTS) == "TestNovaOpsSubject"


def test_subject_database_count_subjects_returns_zero_for_an_empty_collection(test_subject_database):
    assert test_subject_database.count_subjects() == 0


def test_subject_database_insert_subjects_writes_each_subject_with_its_id_from_its_name(
    test_subject_database, test_weaviate_settings
):
    test_subject_database.insert_subjects(THREE_SUBJECTS)
    assert test_subject_database.count_subjects() == 3
    found = {item["id"]: item["properties"] for item in read_objects(test_weaviate_settings)}
    assert found == {
        id_of(subject.name): {"name": subject.name, "description": subject.description} for subject in THREE_SUBJECTS
    }


# --- Search (stage 7) -------------------------------------------------------------
# Under cosine distance every vector of one constant value points the same way, so
# the search subjects get vectors at an angle in the plane of the first two elements.


def direction_vector(degrees: float) -> tuple[float, ...]:
    angle = math.radians(degrees)
    return (math.cos(angle), math.sin(angle)) + (0.0,) * (VECTOR_SIZE - 2)


SEARCH_SUBJECTS = (
    SubjectRecord("careers_titles_and_promotions", "levels, titles, career growth, promotions", direction_vector(0)),
    SubjectRecord("performance_and_feedback", "reviews, performance management, feedback", direction_vector(30)),
    SubjectRecord("pay_and_benefits", "compensation, insurance, retirement, perks", direction_vector(60)),
)


def test_subject_database_search_by_vector_returns_every_subject_nearest_first_with_its_similarity(
    test_subject_database,
):
    test_subject_database.insert_subjects(SEARCH_SUBJECTS)
    found = test_subject_database.search_by_vector(direction_vector(10), limit=3)
    assert [subject.name for subject in found] == [subject.name for subject in SEARCH_SUBJECTS]
    expected = [math.cos(math.radians(degrees)) for degrees in (10, 20, 50)]
    assert [subject.similarity for subject in found] == pytest.approx(expected, abs=0.000001)
