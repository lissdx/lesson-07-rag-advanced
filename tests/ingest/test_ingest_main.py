"""Tests of the command ingest, with stubs in place of ChunkDatabase, the OpenAI client and the strategies."""

import io
import shutil
import sys
from pathlib import Path
from types import SimpleNamespace

import anyio
import openai
import pytest

import rag_advanced.ingest.main as ingest_main
from rag_advanced.db.chunk_database import ChunksRefusedError
from rag_advanced.db.collection_definition import Audience, CollectionKind, CollectionState, CollectionStateKind
from rag_advanced.db.collection_hints import differing_collection_note, incomplete_collection_hint
from rag_advanced.db.weaviate_database import DatabaseUnavailableError
from rag_advanced.ingest.ingest_pipeline.processors.chunking.strategy.chunking_strategy import ChunkingStrategy
from rag_advanced.ingest.ingest_pipeline.processors.embedding.strategy.embedding_strategy import EmbeddingStrategy
from rag_advanced.ingest.ingest_pipeline.processors.tagging.strategy.subject_tagging_strategy import (
    SubjectTaggingStrategy,
)
from rag_advanced.ingest.main import create_ingest_pipeline, main
from rag_advanced.settings import load_settings

REPOSITORY_ROOT = Path(__file__).parents[2]
COLLECTION_NAME = "TestOtherChunk"
PRODUCTION_COLLECTION_NAME = "NovaOpsChunk"
SECRET_NAME = "OPENAI_API_KEY"
SECRET_VALUE = "test-value-of-the-secret"
MISSING = CollectionState(COLLECTION_NAME, CollectionStateKind.MISSING, ())
MATCHING = CollectionState(COLLECTION_NAME, CollectionStateKind.MATCHING, ())
DIFFERING = CollectionState(COLLECTION_NAME, CollectionStateKind.DIFFERING, ("property 'subjects' is missing",))

PROMOTION = "# Promotion\n\nPromotion cycles run twice per year.\n\nA promotion follows calibration.\n"
SEVERANCE = "# Severance\n\nSeverance depends on tenure.\n"


class StubChunkDatabase:
    """Stands in for ChunkDatabase: returns the given state; records the operations in `log` and the chunks in `records`."""

    def __init__(self, state: CollectionState = MATCHING) -> None:
        self.state = state
        self.log: list[str] = []
        self.records: list = []

    def __enter__(self):
        return self

    def __exit__(self, *exc_info):
        return None

    def check_collection(self) -> CollectionState:
        return self.state

    def replace_chunks(self, chunks) -> None:
        self.log.append("replace_chunks")
        self.records = list(chunks)

    def count_chunks(self) -> int:
        self.log.append("count_chunks")
        return len(self.records)


class RefusingChunkDatabase(StubChunkDatabase):
    """Refuses one chunk of every write."""

    def replace_chunks(self, chunks) -> None:
        self.log.append("replace_chunks")
        raise ChunksRefusedError(1, len(chunks), "vector lengths differ")


class UnavailableChunkDatabase:
    """Stands in for ChunkDatabase when Weaviate does not answer over REST."""

    def __enter__(self):
        raise DatabaseUnavailableError("REST", "127.0.0.1", 8080, "connection refused")

    def __exit__(self, *exc_info):
        return None


class StubOpenAIClient:
    """Stands in for the OpenAI client; the stub strategies never use it."""

    def __enter__(self):
        return self

    def __exit__(self, *exc_info):
        return None


class StubSubjectTaggingStrategy(SubjectTaggingStrategy):
    def tag(self, document_text: str) -> tuple[str, ...]:
        return ("careers_titles_and_promotions",) if "Promotion" in document_text else ("severance_and_termination",)


class FailingSubjectTaggingStrategy(SubjectTaggingStrategy):
    def tag(self, document_text: str) -> tuple[str, ...]:
        raise openai.OpenAIError("the model is not available")


class StubChunkingStrategy(ChunkingStrategy):
    """Cuts a text at its blank lines."""

    def chunk(self, document_text: str) -> list[str]:
        return document_text.split("\n\n")


class StubEmbeddingStrategy(EmbeddingStrategy):
    def embed(self, text: str) -> tuple[float, ...]:
        return (float(len(text)), 1.0)


class StubTerminalInput(io.StringIO):
    """Standard input that is a terminal, holding what is typed into it."""

    def isatty(self) -> bool:
        return True


@pytest.fixture
def project(tmp_path, monkeypatch) -> Path:
    """A project folder with the repository's settings.toml, a .env.example and two documents; the secret set."""
    shutil.copy(REPOSITORY_ROOT / "settings.toml", tmp_path / "settings.toml")
    (tmp_path / ".env.example").write_text(f"{SECRET_NAME}=\n")
    write_document(tmp_path, "manager_playbook", "promotion.md", "manager", PROMOTION)
    write_document(tmp_path, "handbook", "severance.md", "all", SEVERANCE)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv(SECRET_NAME, SECRET_VALUE)
    return tmp_path


def write_document(project_folder: Path, corpus: str, file_name: str, audience: str, body: str) -> None:
    path = project_folder / "data" / corpus / file_name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"---\nlast_updated: 2024-08-05\ncorpus: {corpus}\naudience: {audience}\n---\n\n{body}")


class StubbedRun:
    """Replaces ChunkDatabase, the OpenAI client and the three factories of ingest/main.py; records what they get."""

    def __init__(self, monkeypatch, database, subject_tagging_strategy: SubjectTaggingStrategy) -> None:
        self.database = database
        self.chunking_settings: list = []
        self.collection_names: list[str] = []
        monkeypatch.setattr(ingest_main, "ChunkDatabase", self._open_database)
        monkeypatch.setattr(ingest_main, "OpenAIClient", StubOpenAIClient)
        monkeypatch.setattr(
            ingest_main,
            "SubjectTaggingStrategyFactory",
            SimpleNamespace(create=lambda settings, openai_client: subject_tagging_strategy),
        )
        monkeypatch.setattr(ingest_main, "ChunkingStrategyFactory", SimpleNamespace(create=self._create_chunking_strategy))
        monkeypatch.setattr(
            ingest_main,
            "EmbeddingStrategyFactory",
            SimpleNamespace(create=lambda settings, openai_client: StubEmbeddingStrategy()),
        )

    def _open_database(self, weaviate_settings):
        self.collection_names.append(weaviate_settings.collections.chunks)
        return self.database

    def _create_chunking_strategy(self, settings) -> ChunkingStrategy:
        self.chunking_settings.append(settings.ingest.chunking.fixed_size)
        return StubChunkingStrategy()


def run_main(monkeypatch, *arguments: str) -> int:
    """Run ingest into the collection of the tests, COLLECTION_NAME, with the given arguments."""
    return run_main_with_arguments(monkeypatch, "--weaviate-collection", COLLECTION_NAME, *arguments)


def run_main_with_arguments(monkeypatch, *arguments: str) -> int:
    monkeypatch.setattr(sys, "argv", ["ingest", *arguments])
    return main()


def test_create_ingest_pipeline_run_passes_every_chunk_to_the_chunk_database(project):
    database = StubChunkDatabase()
    settings = load_settings(project)
    pipeline = create_ingest_pipeline(
        settings, database, StubSubjectTaggingStrategy(), StubChunkingStrategy(), StubEmbeddingStrategy()
    )
    result = anyio.run(pipeline.run)
    assert database.log == ["replace_chunks", "count_chunks"]
    assert [(record.source, record.text) for record in database.records] == [
        ("handbook/severance.md", "# Severance"),
        ("handbook/severance.md", "Severance depends on tenure.\n"),
        ("manager_playbook/promotion.md", "# Promotion"),
        ("manager_playbook/promotion.md", "Promotion cycles run twice per year."),
        ("manager_playbook/promotion.md", "A promotion follows calibration.\n"),
    ]
    promotion_record = database.records[2]
    assert promotion_record.audience is Audience.MANAGER
    assert promotion_record.subjects == ("careers_titles_and_promotions",)
    assert promotion_record.vector == (float(len("# Promotion")), 1.0)
    assert [(report.metadata.source, report.chunk_count) for report in result.documents] == [
        ("handbook/severance.md", 2),
        ("manager_playbook/promotion.md", 3),
    ]
    assert result.chunk_count == 5


def test_main_prints_the_parameters_and_the_report(project, monkeypatch, capsys):
    StubbedRun(monkeypatch, StubChunkDatabase(), StubSubjectTaggingStrategy())
    assert run_main(monkeypatch) == 0
    output = capsys.readouterr()
    lines = output.out.splitlines()
    assert lines[:4] == [
        f"source     {load_settings(project).ingest.defaults.source}",
        "strategy   fixed_size: tokenizer='word', chunk_size=250, chunk_overlap=50",
        "embedding  text-embedding-3-large",
        "tagging    gpt-6-luna, reasoning_effort='xhigh'",
    ]
    assert lines[4].split() == ["handbook/severance.md", "all", "2024-08-05", "severance_and_termination", "2", "chunks"]
    assert lines[5].split() == [
        "manager_playbook/promotion.md", "manager", "2024-08-05", "careers_titles_and_promotions", "3", "chunks"
    ]
    assert lines[6] == "wrote 5 chunks of 2 documents to TestOtherChunk"
    assert len(lines) == 7
    assert output.err == ""
    assert SECRET_VALUE not in output.out


def test_main_passes_a_given_chunk_size_to_the_chunking_strategy(project, monkeypatch):
    run = StubbedRun(monkeypatch, StubChunkDatabase(), StubSubjectTaggingStrategy())
    assert run_main(monkeypatch, "--chunk-size", "100") == 0
    assert [settings.chunk_size for settings in run.chunking_settings] == [100]


def test_main_refuses_a_key_of_the_strategy_not_chosen(project, monkeypatch, capsys):
    run = StubbedRun(monkeypatch, StubChunkDatabase(), StubSubjectTaggingStrategy())
    assert run_main(monkeypatch, "--strategy", "fixed_size", "--min-sentences-per-chunk", "2") == 1
    error = capsys.readouterr().err
    assert error.startswith("settings: ")
    assert "min_sentences_per_chunk" in error
    assert "Extra inputs are not permitted" in error
    assert run.database.log == []


def test_main_fails_without_a_settings_file(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    assert run_main(monkeypatch) == 1
    assert capsys.readouterr().err.startswith("settings: settings.toml was not found")


def test_main_fails_without_the_secret_and_shows_only_its_name(project, monkeypatch, capsys):
    run = StubbedRun(monkeypatch, StubChunkDatabase(), StubSubjectTaggingStrategy())
    monkeypatch.delenv(SECRET_NAME)
    assert run_main(monkeypatch) == 1
    error = capsys.readouterr().err
    assert error.startswith("secrets: ")
    assert SECRET_NAME in error
    assert "Copy .env.example to .env and fill it in." in error
    assert run.database.log == []


def test_main_fails_on_a_missing_collection_before_any_model_call(project, monkeypatch, capsys):
    run = StubbedRun(monkeypatch, StubChunkDatabase(MISSING), FailingSubjectTaggingStrategy())
    assert run_main(monkeypatch) == 1
    assert capsys.readouterr().err == (
        f"{MISSING.message}\nRun: uv run migrate chunks --weaviate-collection TestOtherChunk\n"
    )
    assert run.database.log == []
    assert run.chunking_settings == []


def test_main_fails_on_a_differing_collection_before_any_model_call(project, monkeypatch, capsys):
    run = StubbedRun(monkeypatch, StubChunkDatabase(DIFFERING), FailingSubjectTaggingStrategy())
    assert run_main(monkeypatch) == 1
    assert capsys.readouterr().err == (
        f"{DIFFERING.message}\n{differing_collection_note(CollectionKind.CHUNKS, COLLECTION_NAME)}\n"
    )
    assert run.database.log == []


def test_main_passes_the_given_collection_to_chunk_database(project, monkeypatch):
    run = StubbedRun(monkeypatch, StubChunkDatabase(), StubSubjectTaggingStrategy())
    assert run_main(monkeypatch) == 0
    assert run.collection_names == [COLLECTION_NAME]


def test_main_refuses_to_run_without_a_collection_before_the_settings_are_read(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)  # no settings.toml here: the refusal comes first
    assert run_main_with_arguments(monkeypatch) == 1
    error = capsys.readouterr().err
    assert "--weaviate-collection is required" in error
    assert "settings" not in error


def test_main_fills_the_production_collection_after_yes(project, monkeypatch, capsys):
    production_state = CollectionState(PRODUCTION_COLLECTION_NAME, CollectionStateKind.MATCHING, ())
    run = StubbedRun(monkeypatch, StubChunkDatabase(production_state), StubSubjectTaggingStrategy())
    monkeypatch.setattr(sys, "stdin", StubTerminalInput("yes\n"))
    assert run_main_with_arguments(monkeypatch, "--weaviate-collection", PRODUCTION_COLLECTION_NAME) == 0
    assert run.collection_names == [PRODUCTION_COLLECTION_NAME]
    assert run.database.log == ["replace_chunks", "count_chunks"]
    assert "This is the production collection NovaOpsChunk. Are you sure? (yes/no)" in capsys.readouterr().err


@pytest.mark.parametrize("stdin", [StubTerminalInput("no\n"), StubTerminalInput(""), io.StringIO("yes\n")])
def test_main_changes_nothing_in_the_production_collection_without_yes(project, monkeypatch, capsys, stdin):
    run = StubbedRun(monkeypatch, StubChunkDatabase(), FailingSubjectTaggingStrategy())
    monkeypatch.delenv(SECRET_NAME)  # the question comes before the secrets
    monkeypatch.setattr(sys, "stdin", stdin)
    assert run_main_with_arguments(monkeypatch, "--weaviate-collection", PRODUCTION_COLLECTION_NAME) == 1
    assert "not confirmed; nothing was changed" in capsys.readouterr().err
    assert run.collection_names == []
    assert run.database.log == []


def test_main_fails_when_weaviate_does_not_answer(project, monkeypatch, capsys):
    StubbedRun(monkeypatch, StubChunkDatabase(), StubSubjectTaggingStrategy())
    monkeypatch.setattr(ingest_main, "ChunkDatabase", lambda weaviate_settings: UnavailableChunkDatabase())
    assert run_main(monkeypatch) == 1
    error = capsys.readouterr().err
    assert "Weaviate does not answer over REST at 127.0.0.1:8080" in error
    assert "Run: make weaviate-up" in error


def test_main_leaves_the_collection_unchanged_when_the_tagging_fails(project, monkeypatch, capsys):
    run = StubbedRun(monkeypatch, StubChunkDatabase(), FailingSubjectTaggingStrategy())
    assert run_main(monkeypatch) == 1
    assert capsys.readouterr().err == "OpenAI: the model is not available\nThe collection was not changed.\n"
    assert run.database.log == []


def test_main_leaves_the_collection_unchanged_for_a_broken_document(project, monkeypatch, capsys):
    run = StubbedRun(monkeypatch, StubChunkDatabase(), StubSubjectTaggingStrategy())
    write_document(project, "handbook", "broken.md", "everyone", SEVERANCE)
    assert run_main(monkeypatch) == 1
    assert capsys.readouterr().err == (
        "ingest: handbook/broken.md: audience 'everyone' is not one of all, manager\n"
        "The collection was not changed.\n"
    )
    assert run.database.log == []


def test_main_reports_an_incomplete_collection_when_the_write_is_refused(project, monkeypatch, capsys):
    StubbedRun(monkeypatch, RefusingChunkDatabase(), StubSubjectTaggingStrategy())
    assert run_main(monkeypatch) == 1
    error = capsys.readouterr().err
    assert error.startswith("ingest: the chunks were not fully replaced: Weaviate refused 1 of 5 chunks")
    assert error.endswith(f"{incomplete_collection_hint(COLLECTION_NAME)}\n")
    assert "was not changed" not in error
