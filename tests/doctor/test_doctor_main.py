"""Tests of the command doctor."""

import shutil
import sys
from pathlib import Path

import pytest

import rag_advanced.doctor.main as doctor_main
from rag_advanced.db.chunk_database import DatabaseUnavailableError
from rag_advanced.db.collection_definition import CollectionState, CollectionStateKind
from rag_advanced.db.collection_hints import differing_collection_note
from rag_advanced.doctor.main import CheckOutcome, CheckResult, format_report, main, run_checks

REPOSITORY_ROOT = Path(__file__).parents[2]
SECRET_NAME = "OPENAI_API_KEY"
SECRET_VALUE = "doctor-test-secret-value"
CHECK_NAMES = ("settings", "secrets", "weaviate-rest", "weaviate-grpc", "collection")
COLLECTION_NAME = "NovaOpsChunk"
MISSING = CollectionState(COLLECTION_NAME, CollectionStateKind.MISSING, ())
MATCHING = CollectionState(COLLECTION_NAME, CollectionStateKind.MATCHING, ())
DIFFERING = CollectionState(COLLECTION_NAME, CollectionStateKind.DIFFERING, ("property 'subjects' is missing",))


class StubChunkDatabase:
    """Stands in for ChunkDatabase: check_collection returns the given state; log records the operations called."""

    def __init__(self, state: CollectionState) -> None:
        self.state = state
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


class UnavailableChunkDatabase:
    """Stands in for ChunkDatabase when Weaviate does not answer over the given protocol."""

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


def use_database(monkeypatch, database) -> None:
    monkeypatch.setattr(doctor_main, "ChunkDatabase", lambda weaviate_settings: database)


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


def test_main_reports_ready_when_every_check_passes(project, monkeypatch, capsys):
    database = StubChunkDatabase(MATCHING)
    use_database(monkeypatch, database)
    exit_code, output = run_doctor(monkeypatch, capsys)
    assert exit_code == 0
    assert outcomes(output) == dict.fromkeys(CHECK_NAMES, "ok")
    assert output.splitlines()[-1] == "ready"
    assert "collection NovaOpsChunk matches the definition" in output
    assert database.log == ["open", "check_collection", "close"]


def test_main_reports_the_settings_file_and_the_secret_names(project, monkeypatch, capsys):
    use_database(monkeypatch, StubChunkDatabase(MATCHING))
    _, output = run_doctor(monkeypatch, capsys)
    assert str(project / "settings.toml") in line_of(output, "settings")
    assert SECRET_NAME in line_of(output, "secrets")
    assert "127.0.0.1:8080" in line_of(output, "weaviate-rest")
    assert "127.0.0.1:50051" in line_of(output, "weaviate-grpc")


def test_main_skips_every_other_check_without_a_settings_file(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    use_database(monkeypatch, StubChunkDatabase(MATCHING))
    exit_code, output = run_doctor(monkeypatch, capsys)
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
    text = (project / "settings.toml").read_text().replace('collection = "NovaOpsChunk"', "")
    (project / "settings.toml").write_text(text)
    use_database(monkeypatch, StubChunkDatabase(MATCHING))
    exit_code, output = run_doctor(monkeypatch, capsys)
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
    use_database(monkeypatch, StubChunkDatabase(MATCHING))
    exit_code, output = run_doctor(monkeypatch, capsys)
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
    use_database(monkeypatch, UnavailableChunkDatabase("REST", 8080))
    exit_code, output = run_doctor(monkeypatch, capsys)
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
    use_database(monkeypatch, UnavailableChunkDatabase("gRPC", 50051))
    exit_code, output = run_doctor(monkeypatch, capsys)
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
    use_database(monkeypatch, StubChunkDatabase(MISSING))
    exit_code, output = run_doctor(monkeypatch, capsys)
    assert exit_code == 1
    assert outcomes(output)["collection"] == "FAIL"
    assert "collection NovaOpsChunk is missing" in output
    assert "Run: make migrate" in output
    assert output.splitlines()[-1] == "not ready"


def test_main_fails_the_collection_check_on_a_differing_collection(project, monkeypatch, capsys):
    use_database(monkeypatch, StubChunkDatabase(DIFFERING))
    exit_code, output = run_doctor(monkeypatch, capsys)
    assert exit_code == 1
    assert outcomes(output)["collection"] == "FAIL"
    assert "collection NovaOpsChunk differs from the definition:" in output
    assert "property 'subjects' is missing" in output
    assert " ".join(differing_collection_note(COLLECTION_NAME).split()) in " ".join(output.split())
    assert output.splitlines()[-1] == "not ready"


def test_run_checks_returns_the_checks_in_order(project, monkeypatch):
    use_database(monkeypatch, StubChunkDatabase(MATCHING))
    assert [result.name for result in run_checks({})] == list(CHECK_NAMES)


def test_main_checks_a_given_collection_and_names_it_in_the_hint(project, monkeypatch, capsys):
    collection_names = []

    def create_database(weaviate_settings):
        collection_names.append(weaviate_settings.collection)
        return StubChunkDatabase(CollectionState("TestOtherChunk", CollectionStateKind.MISSING, ()))

    monkeypatch.setattr(doctor_main, "ChunkDatabase", create_database)
    exit_code, output = run_doctor(monkeypatch, capsys, "--weaviate-collection", "TestOtherChunk")
    assert exit_code == 1
    assert collection_names == ["TestOtherChunk"]
    assert "collection TestOtherChunk is missing" in output
    assert "Run: uv run migrate --weaviate-collection TestOtherChunk" in output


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
