"""Tests of open_query_resources: the costly resources of the server's runs, opened once and closed in reverse."""

from pathlib import Path

import pytest

from rag_advanced.server.query import query_resources
from rag_advanced.server.query.query_resources import open_query_resources
from rag_advanced.settings import load_settings


class RecordingChunkDatabase:
    """Records its opening and closing in the shared log."""

    log: list[str]

    def __init__(self, weaviate_settings: object) -> None:
        self.weaviate_settings = weaviate_settings

    def __enter__(self) -> "RecordingChunkDatabase":
        self.log.append("open chunk database")
        return self

    def __exit__(self, *exc_info: object) -> None:
        self.log.append("close chunk database")


class RecordingSubjectDatabase:
    """Records its opening, its count, any check and its closing in the shared log; holds 9 subjects."""

    log: list[str]

    def __init__(self, weaviate_settings: object) -> None:
        self.weaviate_settings = weaviate_settings

    def __enter__(self) -> "RecordingSubjectDatabase":
        self.log.append("open subject database")
        return self

    def __exit__(self, *exc_info: object) -> None:
        self.log.append("close subject database")

    def count_subjects(self) -> int:
        self.log.append("count subjects")
        return 9

    def check_collection(self) -> object:
        self.log.append("check subject collection")
        raise AssertionError("open_query_resources checks no collection")


class RecordingOpenAIClient:
    """Records its opening and closing in the shared log."""

    log: list[str]

    def __enter__(self) -> "RecordingOpenAIClient":
        self.log.append("open OpenAI client")
        return self

    def __exit__(self, *exc_info: object) -> None:
        self.log.append("close OpenAI client")


class FailingOpenAIClient:
    """Fails to open."""

    def __enter__(self) -> "FailingOpenAIClient":
        raise RuntimeError("the OpenAI client could not be opened")

    def __exit__(self, *exc_info: object) -> None:
        raise AssertionError("a client that did not open is not closed")


@pytest.fixture
def log(monkeypatch) -> list[str]:
    """The shared log of the doubles, put in place of the resources of query_resources."""
    shared_log: list[str] = []
    for double in (RecordingChunkDatabase, RecordingSubjectDatabase, RecordingOpenAIClient):
        monkeypatch.setattr(double, "log", shared_log, raising=False)
    strategies = object()

    def recording_load_secrets(base_dir: Path) -> None:
        shared_log.append("load secrets")

    def recording_create_query_strategies(settings, openai_client, chunk_database) -> object:
        assert isinstance(openai_client, RecordingOpenAIClient)
        assert isinstance(chunk_database, RecordingChunkDatabase)
        shared_log.append("create strategies")
        return strategies

    monkeypatch.setattr(query_resources, "load_secrets", recording_load_secrets)
    monkeypatch.setattr(query_resources, "ChunkDatabase", RecordingChunkDatabase)
    monkeypatch.setattr(query_resources, "SubjectDatabase", RecordingSubjectDatabase)
    monkeypatch.setattr(query_resources, "OpenAIClient", RecordingOpenAIClient)
    monkeypatch.setattr(query_resources, "create_query_strategies", recording_create_query_strategies)
    return shared_log


def test_query_resources_opens_each_resource_once_and_closes_them_in_reverse_order(log):
    with open_query_resources(load_settings()):
        log.append("runs")

    assert log == [
        "load secrets",
        "open chunk database",
        "open subject database",
        "open OpenAI client",
        "create strategies",
        "count subjects",
        "runs",
        "close OpenAI client",
        "close subject database",
        "close chunk database",
    ]


def test_query_resources_counts_the_subjects_and_checks_no_collection(log):
    with open_query_resources(load_settings()) as resources:
        checked_subject_collection = resources.checked_subject_collection

    assert isinstance(checked_subject_collection.subject_database, RecordingSubjectDatabase)
    assert checked_subject_collection.subject_count == 9
    assert "check subject collection" not in log


def test_query_resources_closes_what_it_opened_when_an_opening_fails(log, monkeypatch):
    monkeypatch.setattr(query_resources, "OpenAIClient", FailingOpenAIClient)

    with pytest.raises(RuntimeError, match="could not be opened"):
        with open_query_resources(load_settings()):
            log.append("runs")

    assert log == [
        "load secrets",
        "open chunk database",
        "open subject database",
        "close subject database",
        "close chunk database",
    ]
