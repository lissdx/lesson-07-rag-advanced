"""Tests of the command migrate, the database setup."""

import io
import sys
from pathlib import Path

import pytest

import rag_advanced.migrate.main as migrate_main
from rag_advanced.db.chunk_database import DatabaseUnavailableError
from rag_advanced.db.collection_definition import CollectionState, CollectionStateKind
from rag_advanced.db.collection_hints import differing_collection_note
from rag_advanced.migrate.main import main, migrate_collection

REPOSITORY_ROOT = Path(__file__).parents[2]
COLLECTION_NAME = "NovaOpsChunk"
OTHER_COLLECTION_NAME = "TestOtherChunk"
MISSING = CollectionState(COLLECTION_NAME, CollectionStateKind.MISSING, ())
MATCHING = CollectionState(COLLECTION_NAME, CollectionStateKind.MATCHING, ())
DIFFERING = CollectionState(COLLECTION_NAME, CollectionStateKind.DIFFERING, ("property 'subjects' is missing",))
OTHER_MATCHING = CollectionState(OTHER_COLLECTION_NAME, CollectionStateKind.MATCHING, ())


class StubTerminalInput(io.StringIO):
    """Standard input that is a terminal, holding what is typed into it."""

    def isatty(self) -> bool:
        return True


class StubChunkDatabase:
    """Stands in for ChunkDatabase: check_collection returns the given state; log records the operations called."""

    def __init__(self, state: CollectionState) -> None:
        self.state = state
        self.log: list[str] = []

    def __enter__(self):
        return self

    def __exit__(self, *exc_info):
        return None

    def check_collection(self) -> CollectionState:
        return self.state

    def create_collection(self) -> None:
        self.log.append("create_collection")

    def delete_collection(self) -> None:
        self.log.append("delete_collection")


class UnavailableChunkDatabase:
    """Stands in for ChunkDatabase when Weaviate does not answer over the given protocol."""

    def __init__(self, protocol: str) -> None:
        self.protocol = protocol

    def __enter__(self):
        raise DatabaseUnavailableError(self.protocol, "127.0.0.1", 8080, "connection refused")

    def __exit__(self, *exc_info):
        return None


def run_main(monkeypatch, *arguments: str) -> int:
    monkeypatch.setattr(sys, "argv", ["migrate", *arguments])
    return main()


def test_migrate_collection_creates_a_missing_collection(capsys):
    database = StubChunkDatabase(MISSING)
    assert migrate_collection(database, recreate=False) == 0
    assert database.log == ["create_collection"]
    assert capsys.readouterr().out == "created collection NovaOpsChunk\n"


def test_migrate_collection_leaves_a_matching_collection(capsys):
    database = StubChunkDatabase(MATCHING)
    assert migrate_collection(database, recreate=False) == 0
    assert database.log == []
    assert capsys.readouterr().out == "collection NovaOpsChunk matches the definition; nothing to do\n"


def test_migrate_collection_fails_on_a_differing_collection_without_changing_it(capsys):
    database = StubChunkDatabase(DIFFERING)
    assert migrate_collection(database, recreate=False) == 1
    assert database.log == []
    output = capsys.readouterr()
    assert output.out == ""
    assert output.err == f"{DIFFERING.message}\n{differing_collection_note(COLLECTION_NAME)}\n"
    assert "uv run migrate --recreate --weaviate-collection NovaOpsChunk" in output.err


@pytest.mark.parametrize("state", [DIFFERING, MATCHING])
def test_migrate_collection_recreates_an_existing_collection_with_recreate(capsys, state):
    database = StubChunkDatabase(state)
    assert migrate_collection(database, recreate=True) == 0
    assert database.log == ["delete_collection", "create_collection"]
    assert capsys.readouterr().out == "deleted collection NovaOpsChunk\ncreated collection NovaOpsChunk\n"


def test_migrate_collection_creates_a_missing_collection_with_recreate(capsys):
    database = StubChunkDatabase(MISSING)
    assert migrate_collection(database, recreate=True) == 0
    assert database.log == ["create_collection"]
    assert capsys.readouterr().out == "created collection NovaOpsChunk\n"


def test_main_passes_the_weaviate_settings_to_chunk_database(monkeypatch, capsys):
    database = StubChunkDatabase(MISSING)
    requests = []

    def create_database(weaviate_settings):
        requests.append(weaviate_settings)
        return database

    monkeypatch.chdir(REPOSITORY_ROOT)
    monkeypatch.setattr(migrate_main, "ChunkDatabase", create_database)
    assert run_main(monkeypatch) == 0
    assert [settings.collection for settings in requests] == [COLLECTION_NAME]
    assert database.log == ["create_collection"]


def test_main_passes_recreate_to_migrate_collection(monkeypatch):
    database = StubChunkDatabase(OTHER_MATCHING)
    collection_names = []

    def create_database(weaviate_settings):
        collection_names.append(weaviate_settings.collection)
        return database

    monkeypatch.chdir(REPOSITORY_ROOT)
    monkeypatch.setattr(migrate_main, "ChunkDatabase", create_database)
    assert run_main(monkeypatch, "--recreate", "--weaviate-collection", OTHER_COLLECTION_NAME) == 0
    assert collection_names == [OTHER_COLLECTION_NAME]
    assert database.log == ["delete_collection", "create_collection"]


def test_main_passes_a_given_collection_to_chunk_database(monkeypatch):
    collection_names = []

    def create_database(weaviate_settings):
        collection_names.append(weaviate_settings.collection)
        return StubChunkDatabase(OTHER_MATCHING)

    monkeypatch.chdir(REPOSITORY_ROOT)
    monkeypatch.setattr(migrate_main, "ChunkDatabase", create_database)
    assert run_main(monkeypatch, "--weaviate-collection", OTHER_COLLECTION_NAME) == 0
    assert collection_names == [OTHER_COLLECTION_NAME]


def test_main_refuses_recreate_without_a_collection_before_opening_chunk_database(monkeypatch, capsys):
    monkeypatch.chdir(REPOSITORY_ROOT)
    monkeypatch.setattr(migrate_main, "ChunkDatabase", lambda weaviate_settings: pytest.fail("ChunkDatabase opened"))
    assert run_main(monkeypatch, "--recreate") == 1
    assert "--weaviate-collection is required" in capsys.readouterr().err


def test_main_recreates_the_production_collection_after_yes(monkeypatch, capsys):
    database = StubChunkDatabase(MATCHING)
    monkeypatch.chdir(REPOSITORY_ROOT)
    monkeypatch.setattr(migrate_main, "ChunkDatabase", lambda weaviate_settings: database)
    monkeypatch.setattr(sys, "stdin", StubTerminalInput("yes\n"))
    assert run_main(monkeypatch, "--recreate", "--weaviate-collection", COLLECTION_NAME) == 0
    assert database.log == ["delete_collection", "create_collection"]
    assert "This is the production collection NovaOpsChunk. Are you sure? (yes/no)" in capsys.readouterr().err


@pytest.mark.parametrize("stdin", [StubTerminalInput("no\n"), StubTerminalInput("\n"), io.StringIO("yes\n")])
def test_main_changes_nothing_in_the_production_collection_without_yes(monkeypatch, capsys, stdin):
    monkeypatch.chdir(REPOSITORY_ROOT)
    monkeypatch.setattr(migrate_main, "ChunkDatabase", lambda weaviate_settings: pytest.fail("ChunkDatabase opened"))
    monkeypatch.setattr(sys, "stdin", stdin)
    assert run_main(monkeypatch, "--recreate", "--weaviate-collection", COLLECTION_NAME) == 1
    assert "not confirmed; nothing was changed" in capsys.readouterr().err


def test_migrate_collection_names_a_differing_other_collection_in_its_note(capsys):
    state = CollectionState(OTHER_COLLECTION_NAME, CollectionStateKind.DIFFERING, ("property 'subjects' is missing",))
    assert migrate_collection(StubChunkDatabase(state), recreate=False) == 1
    assert "uv run migrate --recreate --weaviate-collection TestOtherChunk" in capsys.readouterr().err


def test_main_fails_when_weaviate_does_not_answer(monkeypatch, capsys):
    monkeypatch.chdir(REPOSITORY_ROOT)
    monkeypatch.setattr(migrate_main, "ChunkDatabase", lambda weaviate_settings: UnavailableChunkDatabase("REST"))
    assert run_main(monkeypatch) == 1
    error = capsys.readouterr().err
    assert "Weaviate does not answer over REST at 127.0.0.1:8080" in error
    assert "Run: make weaviate-up" in error


def test_main_fails_without_a_settings_file(monkeypatch, capsys, tmp_path):
    monkeypatch.chdir(tmp_path)
    assert run_main(monkeypatch) == 1
    assert capsys.readouterr().err.startswith("settings: settings.toml was not found")


def test_main_fails_on_a_broken_settings_file(monkeypatch, capsys, tmp_path):
    (tmp_path / "settings.toml").write_text("[weaviate]\nhost = \n")
    monkeypatch.chdir(tmp_path)
    assert run_main(monkeypatch) == 1
    assert capsys.readouterr().err.startswith("settings: ")


def test_main_fails_on_settings_that_lack_a_table(monkeypatch, capsys, tmp_path):
    (tmp_path / "settings.toml").write_text('[weaviate]\nhost = "127.0.0.1"\n')
    monkeypatch.chdir(tmp_path)
    assert run_main(monkeypatch) == 1
    error = capsys.readouterr().err
    assert error.startswith("settings: ")
    assert "Field required" in error
