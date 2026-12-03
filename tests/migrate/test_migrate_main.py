"""Tests of the command migrate, the database setup, with its subcommands chunks and subjects."""

import io
import sys
from pathlib import Path

import pytest

import rag_advanced.migrate.main as migrate_main
from rag_advanced.db.collection_definition import (
    CollectionKind,
    CollectionState,
    CollectionStateKind,
    collection_name_of,
)
from rag_advanced.db.collection_hints import differing_collection_note
from rag_advanced.db.weaviate_database import DatabaseUnavailableError
from rag_advanced.migrate.main import main, migrate_collection

REPOSITORY_ROOT = Path(__file__).parents[2]
COLLECTION_NAME = "NovaOpsChunk"
OTHER_COLLECTION_NAME = "TestOtherChunk"
SUBJECT_COLLECTION_NAME = "NovaOpsSubject"
OTHER_SUBJECT_COLLECTION_NAME = "TestOtherSubject"
MISSING = CollectionState(COLLECTION_NAME, CollectionStateKind.MISSING, ())
MATCHING = CollectionState(COLLECTION_NAME, CollectionStateKind.MATCHING, ())
DIFFERING = CollectionState(COLLECTION_NAME, CollectionStateKind.DIFFERING, ("property 'subjects' is missing",))
OTHER_MATCHING = CollectionState(OTHER_COLLECTION_NAME, CollectionStateKind.MATCHING, ())
SUBJECT_MISSING = CollectionState(SUBJECT_COLLECTION_NAME, CollectionStateKind.MISSING, ())
SUBJECT_MATCHING = CollectionState(SUBJECT_COLLECTION_NAME, CollectionStateKind.MATCHING, ())
SUBJECT_DIFFERING = CollectionState(
    SUBJECT_COLLECTION_NAME, CollectionStateKind.DIFFERING, ("vector 'subject': index_type is 'hnsw', the definition has 'flat'",)
)


class StubTerminalInput(io.StringIO):
    """Standard input that is a terminal, holding what is typed into it."""

    def isatty(self) -> bool:
        return True


class StubWeaviateDatabase:
    """Stands in for WeaviateDatabase: check_collection returns the given state; log records the operations called."""

    def __init__(self, state: CollectionState, kind: CollectionKind = CollectionKind.CHUNKS) -> None:
        self.state = state
        self.kind = kind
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


class UnavailableWeaviateDatabase:
    """Stands in for WeaviateDatabase when Weaviate does not answer over the given protocol."""

    def __init__(self, protocol: str) -> None:
        self.protocol = protocol

    def __enter__(self):
        raise DatabaseUnavailableError(self.protocol, "127.0.0.1", 8080, "connection refused")

    def __exit__(self, *exc_info):
        return None


class RecordedDatabases:
    """Replaces WeaviateDatabase in migrate.main; requests records the collection and the kind of every opening."""

    def __init__(self, monkeypatch, database: StubWeaviateDatabase) -> None:
        self.database = database
        self.requests: list[tuple[str, CollectionKind]] = []
        monkeypatch.setattr(migrate_main, "WeaviateDatabase", self._open_database)

    def _open_database(self, weaviate_settings, kind):
        self.requests.append((collection_name_of(weaviate_settings, kind), kind))
        self.database.kind = kind
        return self.database


def refuse_database(monkeypatch) -> None:
    monkeypatch.setattr(migrate_main, "WeaviateDatabase", lambda weaviate_settings, kind: pytest.fail("opened"))


def run_main(monkeypatch, *arguments: str) -> int:
    monkeypatch.setattr(sys, "argv", ["migrate", *arguments])
    return main()


# --- migrate_collection: the rules of the setup, for either kind ------------------------------------------------


def test_migrate_collection_creates_a_missing_collection(capsys):
    database = StubWeaviateDatabase(MISSING)
    assert migrate_collection(database, recreate=False) == 0
    assert database.log == ["create_collection"]
    assert capsys.readouterr().out == "created collection NovaOpsChunk\n"


def test_migrate_collection_leaves_a_matching_collection(capsys):
    database = StubWeaviateDatabase(MATCHING)
    assert migrate_collection(database, recreate=False) == 0
    assert database.log == []
    assert capsys.readouterr().out == "collection NovaOpsChunk matches the definition; nothing to do\n"


def test_migrate_collection_fails_on_a_differing_collection_without_changing_it(capsys):
    database = StubWeaviateDatabase(DIFFERING)
    assert migrate_collection(database, recreate=False) == 1
    assert database.log == []
    output = capsys.readouterr()
    assert output.out == ""
    assert output.err == f"{DIFFERING.message}\n{differing_collection_note(CollectionKind.CHUNKS, COLLECTION_NAME)}\n"
    assert "uv run migrate chunks --recreate --weaviate-collection NovaOpsChunk" in output.err


@pytest.mark.parametrize("state", [DIFFERING, MATCHING])
def test_migrate_collection_recreates_an_existing_collection_with_recreate(capsys, state):
    database = StubWeaviateDatabase(state)
    assert migrate_collection(database, recreate=True) == 0
    assert database.log == ["delete_collection", "create_collection"]
    assert capsys.readouterr().out == "deleted collection NovaOpsChunk\ncreated collection NovaOpsChunk\n"


def test_migrate_collection_creates_a_missing_collection_with_recreate(capsys):
    database = StubWeaviateDatabase(MISSING)
    assert migrate_collection(database, recreate=True) == 0
    assert database.log == ["create_collection"]
    assert capsys.readouterr().out == "created collection NovaOpsChunk\n"


def test_migrate_collection_names_a_differing_other_collection_in_its_note(capsys):
    state = CollectionState(OTHER_COLLECTION_NAME, CollectionStateKind.DIFFERING, ("property 'subjects' is missing",))
    assert migrate_collection(StubWeaviateDatabase(state), recreate=False) == 1
    assert "uv run migrate chunks --recreate --weaviate-collection TestOtherChunk" in capsys.readouterr().err


def test_migrate_collection_creates_a_missing_subject_collection(capsys):
    database = StubWeaviateDatabase(SUBJECT_MISSING, CollectionKind.SUBJECTS)
    assert migrate_collection(database, recreate=False) == 0
    assert database.log == ["create_collection"]
    assert capsys.readouterr().out == "created collection NovaOpsSubject\n"


def test_migrate_collection_leaves_a_matching_subject_collection(capsys):
    database = StubWeaviateDatabase(SUBJECT_MATCHING, CollectionKind.SUBJECTS)
    assert migrate_collection(database, recreate=False) == 0
    assert database.log == []
    assert capsys.readouterr().out == "collection NovaOpsSubject matches the definition; nothing to do\n"


def test_migrate_collection_fails_on_a_differing_subject_collection_with_the_note_of_its_kind(capsys):
    database = StubWeaviateDatabase(SUBJECT_DIFFERING, CollectionKind.SUBJECTS)
    assert migrate_collection(database, recreate=False) == 1
    assert database.log == []
    output = capsys.readouterr()
    note = differing_collection_note(CollectionKind.SUBJECTS, SUBJECT_COLLECTION_NAME)
    assert output.err == f"{SUBJECT_DIFFERING.message}\n{note}\n"
    assert "uv run migrate subjects --recreate --weaviate-collection NovaOpsSubject" in output.err
    assert '"uv run ingest subjects --weaviate-collection NovaOpsSubject" fills it again.' in output.err


# --- main: the subcommand -----------------------------------------------------------------------------------------


@pytest.mark.parametrize("arguments", [(), ("other",), ("--weaviate-collection", OTHER_COLLECTION_NAME)])
def test_main_refuses_a_missing_or_unknown_subcommand_before_the_settings(monkeypatch, capsys, arguments):
    monkeypatch.setattr(migrate_main, "load_settings", lambda: pytest.fail("settings loaded"))
    refuse_database(monkeypatch)
    with pytest.raises(SystemExit) as raised:
        run_main(monkeypatch, *arguments)
    assert raised.value.code == 2
    error = capsys.readouterr().err
    assert "usage: migrate" in error
    assert "{chunks,subjects}" in error


@pytest.mark.parametrize(
    ("arguments", "request_"),
    [
        (("chunks",), (COLLECTION_NAME, CollectionKind.CHUNKS)),
        (("chunks", "--weaviate-collection", OTHER_COLLECTION_NAME), (OTHER_COLLECTION_NAME, CollectionKind.CHUNKS)),
        (("subjects",), (SUBJECT_COLLECTION_NAME, CollectionKind.SUBJECTS)),
        (
            ("subjects", "--weaviate-collection", OTHER_SUBJECT_COLLECTION_NAME),
            (OTHER_SUBJECT_COLLECTION_NAME, CollectionKind.SUBJECTS),
        ),
    ],
    ids=["chunks", "chunks-named", "subjects", "subjects-named"],
)
def test_main_opens_the_collection_of_the_subcommand(monkeypatch, arguments, request_):
    databases = RecordedDatabases(monkeypatch, StubWeaviateDatabase(MISSING))
    monkeypatch.chdir(REPOSITORY_ROOT)
    assert run_main(monkeypatch, *arguments) == 0
    assert databases.requests == [request_]
    assert databases.database.log == ["create_collection"]


# --- main: --recreate and the guard -----------------------------------------------------------------------------


@pytest.mark.parametrize("kind", ["chunks", "subjects"])
def test_main_refuses_recreate_without_a_collection_before_opening_the_database(monkeypatch, capsys, kind):
    monkeypatch.chdir(REPOSITORY_ROOT)
    refuse_database(monkeypatch)
    assert run_main(monkeypatch, kind, "--recreate") == 1
    assert "--weaviate-collection is required" in capsys.readouterr().err


@pytest.mark.parametrize(
    ("kind", "collection_name"),
    [
        ("chunks", OTHER_COLLECTION_NAME),
        ("subjects", OTHER_SUBJECT_COLLECTION_NAME),
    ],
)
def test_main_recreates_a_test_collection_without_the_question(monkeypatch, capsys, kind, collection_name):
    databases = RecordedDatabases(monkeypatch, StubWeaviateDatabase(OTHER_MATCHING))
    monkeypatch.chdir(REPOSITORY_ROOT)
    monkeypatch.setattr(sys, "stdin", StubTerminalInput(""))
    assert run_main(monkeypatch, kind, "--recreate", "--weaviate-collection", collection_name) == 0
    assert databases.requests == [(collection_name, CollectionKind(kind))]
    assert databases.database.log == ["delete_collection", "create_collection"]
    assert "Are you sure" not in capsys.readouterr().err


@pytest.mark.parametrize(
    ("kind", "collection_name"),
    [
        ("chunks", COLLECTION_NAME),
        ("subjects", SUBJECT_COLLECTION_NAME),
    ],
)
def test_main_recreates_a_production_collection_after_yes(monkeypatch, capsys, kind, collection_name):
    databases = RecordedDatabases(monkeypatch, StubWeaviateDatabase(MATCHING))
    monkeypatch.chdir(REPOSITORY_ROOT)
    monkeypatch.setattr(sys, "stdin", StubTerminalInput("yes\n"))
    assert run_main(monkeypatch, kind, "--recreate", "--weaviate-collection", collection_name) == 0
    assert databases.database.log == ["delete_collection", "create_collection"]
    question = f"This is the production collection {collection_name}. Are you sure? (yes/no)"
    assert question in capsys.readouterr().err


@pytest.mark.parametrize(
    ("kind", "collection_name"),
    [
        ("chunks", COLLECTION_NAME),
        ("subjects", SUBJECT_COLLECTION_NAME),
        ("subjects", COLLECTION_NAME),
        ("chunks", SUBJECT_COLLECTION_NAME),
    ],
    ids=["chunks", "subjects", "subjects-on-the-chunk-collection", "chunks-on-the-subject-collection"],
)
@pytest.mark.parametrize("stdin", [StubTerminalInput("no\n"), StubTerminalInput("\n"), io.StringIO("yes\n")])
def test_main_changes_nothing_in_a_production_collection_without_yes(
    monkeypatch, capsys, kind, collection_name, stdin
):
    monkeypatch.chdir(REPOSITORY_ROOT)
    refuse_database(monkeypatch)
    stdin.seek(0)
    monkeypatch.setattr(sys, "stdin", stdin)
    assert run_main(monkeypatch, kind, "--recreate", "--weaviate-collection", collection_name) == 1
    error = capsys.readouterr().err
    assert "not confirmed; nothing was changed" in error
    assert collection_name in error


# --- main: Weaviate and the settings ----------------------------------------------------------------------------


def test_main_fails_when_weaviate_does_not_answer(monkeypatch, capsys):
    monkeypatch.chdir(REPOSITORY_ROOT)
    monkeypatch.setattr(migrate_main, "WeaviateDatabase", lambda weaviate_settings, kind: UnavailableWeaviateDatabase("REST"))
    assert run_main(monkeypatch, "chunks") == 1
    error = capsys.readouterr().err
    assert "Weaviate does not answer over REST at 127.0.0.1:8080" in error
    assert "Run: make weaviate-up" in error


def test_main_fails_without_a_settings_file(monkeypatch, capsys, tmp_path):
    monkeypatch.chdir(tmp_path)
    assert run_main(monkeypatch, "chunks") == 1
    assert capsys.readouterr().err.startswith("settings: settings.toml was not found")


def test_main_fails_on_a_broken_settings_file(monkeypatch, capsys, tmp_path):
    (tmp_path / "settings.toml").write_text("[weaviate]\nhost = \n")
    monkeypatch.chdir(tmp_path)
    assert run_main(monkeypatch, "subjects") == 1
    assert capsys.readouterr().err.startswith("settings: ")


def test_main_fails_on_settings_that_lack_a_table(monkeypatch, capsys, tmp_path):
    (tmp_path / "settings.toml").write_text('[weaviate]\nhost = "127.0.0.1"\n')
    monkeypatch.chdir(tmp_path)
    assert run_main(monkeypatch, "chunks") == 1
    error = capsys.readouterr().err
    assert error.startswith("settings: ")
    assert "Field required" in error
