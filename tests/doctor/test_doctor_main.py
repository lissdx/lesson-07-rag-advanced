"""Tests of the command doctor, with its subcommands chunks and subjects."""

import shutil
import sys
from pathlib import Path

import pytest

import rag_advanced.doctor.main as doctor_main
from rag_advanced.db.collection_definition import (
    CollectionKind,
    CollectionState,
    CollectionStateKind,
    collection_name_of,
)
from rag_advanced.db.collection_hints import differing_collection_note
from rag_advanced.db.weaviate_database import DatabaseUnavailableError
from rag_advanced.doctor.main import CheckOutcome, CheckResult, format_report, main, run_checks

REPOSITORY_ROOT = Path(__file__).parents[2]
SECRET_NAME = "OPENAI_API_KEY"
SECRET_VALUE = "doctor-test-secret-value"
CHECK_NAMES = ("settings", "secrets", "weaviate-rest", "weaviate-grpc", "collection")
COLLECTION_NAME = "NovaOpsChunk"
SUBJECT_COLLECTION_NAME = "NovaOpsSubject"
MISSING = CollectionState(COLLECTION_NAME, CollectionStateKind.MISSING, ())
MATCHING = CollectionState(COLLECTION_NAME, CollectionStateKind.MATCHING, ())
DIFFERING = CollectionState(COLLECTION_NAME, CollectionStateKind.DIFFERING, ("property 'subjects' is missing",))
SUBJECT_MISSING = CollectionState(SUBJECT_COLLECTION_NAME, CollectionStateKind.MISSING, ())
SUBJECT_MATCHING = CollectionState(SUBJECT_COLLECTION_NAME, CollectionStateKind.MATCHING, ())
SUBJECT_DIFFERING = CollectionState(
    SUBJECT_COLLECTION_NAME, CollectionStateKind.DIFFERING, ("vector 'subject': index_type is 'hnsw', the definition has 'flat'",)
)


class StubWeaviateDatabase:
    """Stands in for WeaviateDatabase: check_collection returns the given state; log records the operations called."""

    def __init__(self, state: CollectionState) -> None:
        self.state = state
        self.kind = CollectionKind.CHUNKS
        self.log: list[str] = []

    def __enter__(self):
        self.log.append("open")
        return self

    def __exit__(self, *exc_info):
        self.log.append("close")
        return None

    def check_collection(self) -> CollectionState:
        self.log.append("check_collection")
        return self.state


class UnavailableWeaviateDatabase:
    """Stands in for WeaviateDatabase when Weaviate does not answer over the given protocol."""

    def __init__(self, protocol: str, port: int) -> None:
        self.protocol = protocol
        self.port = port

    def __enter__(self):
        raise DatabaseUnavailableError(self.protocol, "127.0.0.1", self.port, "connection refused")

    def __exit__(self, *exc_info):
        return None


@pytest.fixture
def project(tmp_path, monkeypatch):
    """A project folder with the repository's settings.toml and a .env.example; the secret is set."""
    shutil.copy(REPOSITORY_ROOT / "settings.toml", tmp_path / "settings.toml")
    (tmp_path / ".env.example").write_text(f"{SECRET_NAME}=\n")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv(SECRET_NAME, SECRET_VALUE)
    return tmp_path


def use_database(monkeypatch, database) -> list[tuple[str, CollectionKind]]:
    """Replace WeaviateDatabase in doctor.main with `database`; return the requests: the collection and the kind of
    every opening."""
    requests: list[tuple[str, CollectionKind]] = []

    def open_database(weaviate_settings, kind):
        requests.append((collection_name_of(weaviate_settings, kind), kind))
        if hasattr(database, "kind"):
            database.kind = kind
        return database

    monkeypatch.setattr(doctor_main, "WeaviateDatabase", open_database)
    return requests


def run_doctor(monkeypatch, capsys, *arguments: str) -> tuple[int, str]:
    """Run the command; return its exit code and its output, which must never hold the secret's value."""
    monkeypatch.setattr(sys, "argv", ["doctor", *arguments])
    exit_code = main()
    output = capsys.readouterr()
    assert SECRET_VALUE not in output.out + output.err
    return exit_code, output.out


def outcomes(output: str) -> dict[str, str]:
    """The outcome of each check line of a report."""
    return {
        parts[0]: parts[1]
        for line in output.splitlines()
        if (parts := line.split()) and parts[0] in CHECK_NAMES
    }


def line_of(output: str, check_name: str) -> str:
    """The line of one check with the indented lines of its detail that follow it."""
    lines = output.splitlines()
    start = next(index for index, line in enumerate(lines) if line.split()[:1] == [check_name])
    block = [lines[start]]
    for line in lines[start + 1 :]:
        if not line.startswith(" "):
            break
        block.append(line)
    return "\n".join(block)


# --- the subcommand -----------------------------------------------------------------------------------------------


@pytest.mark.parametrize("arguments", [(), ("other",), ("--weaviate-collection", "TestOtherChunk")])
def test_main_refuses_a_missing_or_unknown_subcommand_before_the_settings(monkeypatch, capsys, arguments):
    monkeypatch.setattr(doctor_main, "load_settings", lambda: pytest.fail("settings loaded"))
    monkeypatch.setattr(sys, "argv", ["doctor", *arguments])
    with pytest.raises(SystemExit) as raised:
        main()
    assert raised.value.code == 2
    output = capsys.readouterr()
    assert output.out == ""
    assert "usage: doctor" in output.err
    assert "{chunks,subjects}" in output.err


# --- doctor chunks ------------------------------------------------------------------------------------------------


def test_main_reports_ready_when_every_check_passes(project, monkeypatch, capsys):
    database = StubWeaviateDatabase(MATCHING)
    requests = use_database(monkeypatch, database)
    exit_code, output = run_doctor(monkeypatch, capsys, "chunks")
    assert exit_code == 0
    assert outcomes(output) == dict.fromkeys(CHECK_NAMES, "ok")
    assert output.splitlines()[-1] == "ready"
    assert "collection NovaOpsChunk matches the definition" in output
    assert database.log == ["open", "check_collection", "close"]
    assert requests == [(COLLECTION_NAME, CollectionKind.CHUNKS)]


def test_main_reports_the_settings_file_and_the_secret_names(project, monkeypatch, capsys):
    use_database(monkeypatch, StubWeaviateDatabase(MATCHING))
    _, output = run_doctor(monkeypatch, capsys, "chunks")
    assert str(project / "settings.toml") in line_of(output, "settings")
    assert SECRET_NAME in line_of(output, "secrets")
    assert "127.0.0.1:8080" in line_of(output, "weaviate-rest")
    assert "127.0.0.1:50051" in line_of(output, "weaviate-grpc")


def test_main_skips_every_other_check_without_a_settings_file(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    use_database(monkeypatch, StubWeaviateDatabase(MATCHING))
    exit_code, output = run_doctor(monkeypatch, capsys, "chunks")
    assert exit_code == 1
    assert outcomes(output) == {
        "settings": "FAIL",
        "secrets": "skipped",
        "weaviate-rest": "skipped",
        "weaviate-grpc": "skipped",
        "collection": "skipped",
    }
    assert "settings.toml was not found" in output
    assert "settings-from-toml" in output
    assert output.count("needs settings") == 4
    assert output.splitlines()[-1] == "not ready"


def test_main_fails_the_settings_check_on_settings_that_lack_a_key(project, monkeypatch, capsys):
    original_text = (project / "settings.toml").read_text()
    text = original_text.replace('subjects = "NovaOpsSubject"', "")
    assert text != original_text  # the key was there to remove
    (project / "settings.toml").write_text(text)
    use_database(monkeypatch, StubWeaviateDatabase(MATCHING))
    exit_code, output = run_doctor(monkeypatch, capsys, "chunks")
    assert exit_code == 1
    assert outcomes(output)["settings"] == "FAIL"
    assert "Field required" in output
    assert output.splitlines()[-1] == "not ready"


@pytest.mark.parametrize("value", [None, ""])
def test_main_fails_the_secrets_check_on_a_missing_secret(project, monkeypatch, capsys, value):
    if value is None:
        monkeypatch.delenv(SECRET_NAME)
    else:
        monkeypatch.setenv(SECRET_NAME, value)
    use_database(monkeypatch, StubWeaviateDatabase(MATCHING))
    exit_code, output = run_doctor(monkeypatch, capsys, "chunks")
    assert exit_code == 1
    assert outcomes(output) == {
        "settings": "ok",
        "secrets": "FAIL",
        "weaviate-rest": "ok",
        "weaviate-grpc": "ok",
        "collection": "ok",
    }
    assert SECRET_NAME in line_of(output, "secrets")
    assert "Copy .env.example to .env and fill it in." in output
    assert output.splitlines()[-1] == "not ready"


def test_main_skips_grpc_and_collection_when_rest_fails(project, monkeypatch, capsys):
    use_database(monkeypatch, UnavailableWeaviateDatabase("REST", 8080))
    exit_code, output = run_doctor(monkeypatch, capsys, "chunks")
    assert exit_code == 1
    assert outcomes(output) == {
        "settings": "ok",
        "secrets": "ok",
        "weaviate-rest": "FAIL",
        "weaviate-grpc": "skipped",
        "collection": "skipped",
    }
    assert "Weaviate does not answer over REST at 127.0.0.1:8080" in output
    assert "Run: make weaviate-up" in output
    assert output.count("needs weaviate-rest") == 2
    assert output.splitlines()[-1] == "not ready"


def test_main_skips_collection_when_grpc_fails(project, monkeypatch, capsys):
    use_database(monkeypatch, UnavailableWeaviateDatabase("gRPC", 50051))
    exit_code, output = run_doctor(monkeypatch, capsys, "chunks")
    assert exit_code == 1
    assert outcomes(output) == {
        "settings": "ok",
        "secrets": "ok",
        "weaviate-rest": "ok",
        "weaviate-grpc": "FAIL",
        "collection": "skipped",
    }
    assert "Weaviate does not answer over gRPC at 127.0.0.1:50051" in output
    assert "needs weaviate-grpc" in output
    assert output.splitlines()[-1] == "not ready"


def test_main_fails_the_collection_check_on_a_missing_collection(project, monkeypatch, capsys):
    use_database(monkeypatch, StubWeaviateDatabase(MISSING))
    exit_code, output = run_doctor(monkeypatch, capsys, "chunks")
    assert exit_code == 1
    assert outcomes(output)["collection"] == "FAIL"
    assert "collection NovaOpsChunk is missing" in output
    assert "Run: make migrate" in output
    assert output.splitlines()[-1] == "not ready"


def test_main_fails_the_collection_check_on_a_differing_collection(project, monkeypatch, capsys):
    use_database(monkeypatch, StubWeaviateDatabase(DIFFERING))
    exit_code, output = run_doctor(monkeypatch, capsys, "chunks")
    assert exit_code == 1
    assert outcomes(output)["collection"] == "FAIL"
    assert "collection NovaOpsChunk differs from the definition:" in output
    assert "property 'subjects' is missing" in output
    note = differing_collection_note(CollectionKind.CHUNKS, COLLECTION_NAME)
    assert " ".join(note.split()) in " ".join(output.split())
    assert output.splitlines()[-1] == "not ready"


@pytest.mark.parametrize("kind", list(CollectionKind))
def test_run_checks_returns_the_checks_in_order(project, monkeypatch, kind):
    use_database(monkeypatch, StubWeaviateDatabase(MATCHING))
    assert [result.name for result in run_checks(kind, {})] == list(CHECK_NAMES)


def test_main_checks_a_given_collection_and_names_it_in_the_hint(project, monkeypatch, capsys):
    requests = use_database(monkeypatch, StubWeaviateDatabase(CollectionState("TestOtherChunk", CollectionStateKind.MISSING, ())))
    exit_code, output = run_doctor(monkeypatch, capsys, "chunks", "--weaviate-collection", "TestOtherChunk")
    assert exit_code == 1
    assert requests == [("TestOtherChunk", CollectionKind.CHUNKS)]
    assert "collection TestOtherChunk is missing" in output
    assert "Run: uv run migrate chunks --weaviate-collection TestOtherChunk" in output


# --- doctor subjects ----------------------------------------------------------------------------------------------


def test_main_reports_ready_for_a_matching_subject_collection(project, monkeypatch, capsys):
    database = StubWeaviateDatabase(SUBJECT_MATCHING)
    requests = use_database(monkeypatch, database)
    exit_code, output = run_doctor(monkeypatch, capsys, "subjects")
    assert exit_code == 0
    assert outcomes(output) == dict.fromkeys(CHECK_NAMES, "ok")
    assert "collection NovaOpsSubject matches the definition" in output
    assert output.splitlines()[-1] == "ready"
    assert requests == [(SUBJECT_COLLECTION_NAME, CollectionKind.SUBJECTS)]


def test_main_fails_the_collection_check_on_a_missing_subject_collection(project, monkeypatch, capsys):
    use_database(monkeypatch, StubWeaviateDatabase(SUBJECT_MISSING))
    exit_code, output = run_doctor(monkeypatch, capsys, "subjects")
    assert exit_code == 1
    assert outcomes(output)["collection"] == "FAIL"
    assert "collection NovaOpsSubject is missing" in output
    assert "Run: uv run migrate subjects" in line_of(output, "collection")
    assert "make migrate" not in output
    assert output.splitlines()[-1] == "not ready"


def test_main_fails_the_collection_check_on_a_differing_subject_collection(project, monkeypatch, capsys):
    use_database(monkeypatch, StubWeaviateDatabase(SUBJECT_DIFFERING))
    exit_code, output = run_doctor(monkeypatch, capsys, "subjects")
    assert exit_code == 1
    assert outcomes(output)["collection"] == "FAIL"
    assert "vector 'subject': index_type is 'hnsw', the definition has 'flat'" in output
    note = differing_collection_note(CollectionKind.SUBJECTS, SUBJECT_COLLECTION_NAME)
    assert " ".join(note.split()) in " ".join(output.split())
    assert output.splitlines()[-1] == "not ready"


def test_main_checks_a_given_subject_collection_and_names_it_in_the_hint(project, monkeypatch, capsys):
    state = CollectionState("TestOtherSubject", CollectionStateKind.MISSING, ())
    requests = use_database(monkeypatch, StubWeaviateDatabase(state))
    exit_code, output = run_doctor(monkeypatch, capsys, "subjects", "--weaviate-collection", "TestOtherSubject")
    assert exit_code == 1
    assert requests == [("TestOtherSubject", CollectionKind.SUBJECTS)]
    assert "Run: uv run migrate subjects --weaviate-collection TestOtherSubject" in output


# --- the report ---------------------------------------------------------------------------------------------------


def test_format_report_indents_the_lines_of_a_detail_under_the_first():
    results = [
        CheckResult("collection", CheckOutcome.FAIL, "first line\nsecond line"),
    ]
    assert format_report(results) == (
        "collection    FAIL    first line\n"
        "                      second line\n"
        "not ready"
    )


def test_format_report_ends_with_ready_when_every_check_passes():
    results = [CheckResult("settings", CheckOutcome.OK, "/project/settings.toml")]
    assert format_report(results) == "settings      ok      /project/settings.toml\nready"
