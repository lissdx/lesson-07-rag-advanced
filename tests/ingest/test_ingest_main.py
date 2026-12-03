"""Tests of the command ingest, with stubs in place of ChunkDatabase, SubjectDatabase, the OpenAI client and the
strategies."""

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
from rag_advanced.db.subject_database import SubjectsRefusedError
from rag_advanced.db.weaviate_database import DatabaseUnavailableError
from rag_advanced.ingest.ingest_pipeline.collector.subject_insertion_collector_handler import SubjectIngestResult
from rag_advanced.ingest.ingest_pipeline.processors.chunking.strategy.chunking_strategy import ChunkingStrategy
from rag_advanced.ingest.ingest_pipeline.processors.embedding.strategy.embedding_strategy import EmbeddingStrategy
from rag_advanced.ingest.ingest_pipeline.processors.tagging.strategy.subject_tagging_strategy import (
    SubjectTaggingStrategy,
)
from rag_advanced.ingest.ingest_pipeline.shared.messages.subject_entry import SubjectEntry
from rag_advanced.ingest.main import create_ingest_pipeline, create_subject_ingest_pipeline, format_subject_report, main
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
    # The subject file sits directly in data/, as in the repository; the corpus feeder reads only its folders.
    shutil.copy(REPOSITORY_ROOT / "data" / "subjects.json", tmp_path / "data" / "subjects.json")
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
    """Run ingest chunks into the collection of the tests, COLLECTION_NAME, with the given arguments."""
    return run_main_with_arguments(monkeypatch, "chunks", "--weaviate-collection", COLLECTION_NAME, *arguments)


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
    assert run_main_with_arguments(monkeypatch, "chunks") == 1
    error = capsys.readouterr().err
    assert "--weaviate-collection is required" in error
    assert "settings" not in error


def test_main_fills_the_production_collection_after_yes(project, monkeypatch, capsys):
    production_state = CollectionState(PRODUCTION_COLLECTION_NAME, CollectionStateKind.MATCHING, ())
    run = StubbedRun(monkeypatch, StubChunkDatabase(production_state), StubSubjectTaggingStrategy())
    monkeypatch.setattr(sys, "stdin", StubTerminalInput("yes\n"))
    assert run_main_with_arguments(monkeypatch, "chunks", "--weaviate-collection", PRODUCTION_COLLECTION_NAME) == 0
    assert run.collection_names == [PRODUCTION_COLLECTION_NAME]
    assert run.database.log == ["replace_chunks", "count_chunks"]
    assert "This is the production collection NovaOpsChunk. Are you sure? (yes/no)" in capsys.readouterr().err


@pytest.mark.parametrize("stdin", [StubTerminalInput("no\n"), StubTerminalInput(""), io.StringIO("yes\n")])
def test_main_changes_nothing_in_the_production_collection_without_yes(project, monkeypatch, capsys, stdin):
    run = StubbedRun(monkeypatch, StubChunkDatabase(), FailingSubjectTaggingStrategy())
    monkeypatch.delenv(SECRET_NAME)  # the question comes before the secrets
    monkeypatch.setattr(sys, "stdin", stdin)
    assert run_main_with_arguments(monkeypatch, "chunks", "--weaviate-collection", PRODUCTION_COLLECTION_NAME) == 1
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
    assert error.endswith(f"{incomplete_collection_hint(CollectionKind.CHUNKS, COLLECTION_NAME)}\n")
    assert "was not changed" not in error


# --- The subcommand ---------------------------------------------------------------------------------------------


def fail_when_called(*arguments, **keywords):
    pytest.fail("a database or a model strategy was opened, though the command line was refused")


@pytest.mark.parametrize(
    "arguments",
    [
        (),
        ("other", "--weaviate-collection", COLLECTION_NAME),
        ("--weaviate-collection", COLLECTION_NAME),
        ("subjects", "--weaviate-collection", COLLECTION_NAME, "--strategy", "fixed_size"),
    ],
)
def test_main_refuses_a_missing_or_unknown_subcommand_or_an_option_of_the_other_kind(
    tmp_path, monkeypatch, capsys, arguments
):
    monkeypatch.chdir(tmp_path)  # no settings.toml here: a loaded settings file would show as a settings error
    monkeypatch.setattr(ingest_main, "ChunkDatabase", fail_when_called)
    monkeypatch.setattr(ingest_main, "SubjectDatabase", fail_when_called)
    with pytest.raises(SystemExit) as caught:
        run_main_with_arguments(monkeypatch, *arguments)
    assert caught.value.code == 2
    error = capsys.readouterr().err
    assert "{chunks,subjects}" in error
    assert "settings:" not in error


@pytest.mark.parametrize(
    ("kind", "listed", "not_listed"),
    [
        ("chunks", ["--weaviate-collection", "--source", "--strategy", "--chunk-size", "--include-delim"], []),
        ("subjects", ["--weaviate-collection", "--source"], ["--strategy", "--chunk-size", "--tokenizer"]),
    ],
)
def test_main_help_of_a_subcommand_lists_its_own_options(tmp_path, monkeypatch, capsys, kind, listed, not_listed):
    monkeypatch.chdir(tmp_path)
    with pytest.raises(SystemExit) as caught:
        run_main_with_arguments(monkeypatch, kind, "--help")
    assert caught.value.code == 0
    help_text = capsys.readouterr().out
    assert all(option in help_text for option in listed)
    assert not any(option in help_text for option in not_listed)


# --- ingest subjects --------------------------------------------------------------------------------------------

SUBJECT_COLLECTION_NAME = "TestOtherSubject"
PRODUCTION_SUBJECT_COLLECTION_NAME = "NovaOpsSubject"
SUBJECT_MATCHING = CollectionState(SUBJECT_COLLECTION_NAME, CollectionStateKind.MATCHING, ())
SUBJECT_MISSING = CollectionState(SUBJECT_COLLECTION_NAME, CollectionStateKind.MISSING, ())
SUBJECT_DIFFERING = CollectionState(
    SUBJECT_COLLECTION_NAME,
    CollectionStateKind.DIFFERING,
    ("vector 'subject': index_type is 'hnsw', the definition has 'flat'",),
)
SUBJECT_REFILL = (
    'The collection may be incomplete; run "uv run migrate subjects --recreate --weaviate-collection '
    'TestOtherSubject" first, then "uv run ingest subjects --weaviate-collection TestOtherSubject".'
)


class StubSubjectDatabase:
    """Stands in for SubjectDatabase: returns the given state and counts the subjects it holds before the run and
    those inserted; records the operations in `log` and the subjects in `records`."""

    def __init__(self, state: CollectionState = SUBJECT_MATCHING, held_count: int = 0) -> None:
        self.state = state
        self.held_count = held_count
        self.log: list[str] = []
        self.records: list = []

    def __enter__(self):
        return self

    def __exit__(self, *exc_info):
        return None

    def check_collection(self) -> CollectionState:
        return self.state

    def count_subjects(self) -> int:
        self.log.append("count_subjects")
        return self.held_count + len(self.records)

    def insert_subjects(self, subjects) -> None:
        self.log.append("insert_subjects")
        self.records.extend(subjects)


class RefusingSubjectDatabase(StubSubjectDatabase):
    """Refuses one subject of every insert."""

    def insert_subjects(self, subjects) -> None:
        self.log.append("insert_subjects")
        raise SubjectsRefusedError(1, len(subjects), "vector lengths differ")


class MiscountingSubjectDatabase(StubSubjectDatabase):
    """Counts one subject fewer than were inserted."""

    def count_subjects(self) -> int:
        self.log.append("count_subjects")
        return max(len(self.records) - 1, 0)


class UnavailableSubjectDatabase:
    """Stands in for SubjectDatabase when Weaviate does not answer over REST."""

    def __enter__(self):
        raise DatabaseUnavailableError("REST", "127.0.0.1", 8080, "connection refused")

    def __exit__(self, *exc_info):
        return None


class FailingEmbeddingStrategy(EmbeddingStrategy):
    def embed(self, text: str) -> tuple[float, ...]:
        raise openai.OpenAIError("the model is not available")


class StubbedSubjectRun:
    """Replaces SubjectDatabase, the OpenAI client and the embedding factory of ingest/main.py; records the collection
    names. ChunkDatabase and the tagging factory fail the test when called: the subject ingest makes no LLM call."""

    def __init__(self, monkeypatch, database, embedding_strategy: EmbeddingStrategy | None = None) -> None:
        self.database = database
        self.collection_names: list[str] = []
        strategy = embedding_strategy or StubEmbeddingStrategy()
        monkeypatch.setattr(ingest_main, "SubjectDatabase", self._open_database)
        monkeypatch.setattr(ingest_main, "ChunkDatabase", fail_when_called)
        monkeypatch.setattr(ingest_main, "OpenAIClient", StubOpenAIClient)
        monkeypatch.setattr(ingest_main, "SubjectTaggingStrategyFactory", SimpleNamespace(create=fail_when_called))
        monkeypatch.setattr(
            ingest_main, "EmbeddingStrategyFactory", SimpleNamespace(create=lambda settings, openai_client: strategy)
        )

    def _open_database(self, weaviate_settings):
        self.collection_names.append(weaviate_settings.collections.subjects)
        return self.database


def run_subjects(monkeypatch, *arguments: str) -> int:
    """Run ingest subjects into the subject collection of the tests, SUBJECT_COLLECTION_NAME."""
    return run_main_with_arguments(
        monkeypatch, "subjects", "--weaviate-collection", SUBJECT_COLLECTION_NAME, *arguments
    )


def test_create_subject_ingest_pipeline_run_inserts_every_subject_of_the_file_and_counts_them(project):
    database = StubSubjectDatabase()
    settings = load_settings(project)
    result = anyio.run(create_subject_ingest_pipeline(settings, database, StubEmbeddingStrategy()).run)
    assert database.log == ["insert_subjects", "count_subjects"]
    assert [record.name for record in database.records] == list(settings.subjects.names)
    assert database.records[0].vector == (float(len("pay and benefits: " + database.records[0].description)), 1.0)
    assert result.subject_count == 9
    assert [entry.name for entry in result.subjects] == list(settings.subjects.names)


def test_main_subjects_prints_the_parameters_and_the_report(project, monkeypatch, capsys):
    run = StubbedSubjectRun(monkeypatch, StubSubjectDatabase())
    assert run_subjects(monkeypatch) == 0
    output = capsys.readouterr()
    lines = output.out.splitlines()
    assert lines[:2] == [
        f"source     {load_settings(project).ingest.defaults.subjects_source}",
        "embedding  text-embedding-3-large",
    ]
    assert lines[2] == "pay_and_benefits               compensation, insurance, retirement, perks, allowances"
    assert lines[6] == "careers_titles_and_promotions  levels, titles, career growth, promotions"
    assert lines[11] == "wrote 9 subjects to TestOtherSubject"
    assert len(lines) == 12
    assert output.err == ""
    assert run.collection_names == [SUBJECT_COLLECTION_NAME]
    assert run.database.log == ["count_subjects", "insert_subjects", "count_subjects"]


def test_format_subject_report_pads_the_names_to_the_longest_name():
    result = SubjectIngestResult(
        subjects=(SubjectEntry("travel", "trips, expenses"), SubjectEntry("time_off", "vacation")), subject_count=2
    )
    assert format_subject_report(result, SUBJECT_COLLECTION_NAME) == (
        "travel    trips, expenses\ntime_off  vacation\nwrote 2 subjects to TestOtherSubject"
    )


def test_main_subjects_reads_the_subject_file_given_with_source(project, monkeypatch, capsys):
    run = StubbedSubjectRun(monkeypatch, StubSubjectDatabase())
    other_file = project / "other_subjects.json"
    other_file.write_text('[{"name": "travel", "description": "trips"}, {"name": "equipment", "description": "desks"}]')
    assert run_subjects(monkeypatch, "--source", "other_subjects.json") == 0
    assert [record.name for record in run.database.records] == ["travel", "equipment"]
    lines = capsys.readouterr().out.splitlines()
    assert lines[0] == f"source     {other_file}"
    assert lines[-1] == "wrote 2 subjects to TestOtherSubject"


def test_main_subjects_refuses_to_run_without_a_collection_before_the_settings_are_read(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)  # no settings.toml here: the refusal comes first
    assert run_main_with_arguments(monkeypatch, "subjects") == 1
    error = capsys.readouterr().err
    assert "--weaviate-collection is required" in error
    assert "settings" not in error


def test_main_subjects_fails_without_a_settings_file(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    assert run_subjects(monkeypatch) == 1
    assert capsys.readouterr().err.startswith("settings: settings.toml was not found")


def test_main_subjects_fails_without_the_secret_and_opens_no_database(project, monkeypatch, capsys):
    run = StubbedSubjectRun(monkeypatch, StubSubjectDatabase())
    monkeypatch.delenv(SECRET_NAME)
    assert run_subjects(monkeypatch) == 1
    error = capsys.readouterr().err
    assert error.startswith("secrets: ")
    assert "Copy .env.example to .env and fill it in." in error
    assert run.collection_names == []


def test_main_subjects_fails_when_weaviate_does_not_answer(project, monkeypatch, capsys):
    StubbedSubjectRun(monkeypatch, StubSubjectDatabase())
    monkeypatch.setattr(ingest_main, "SubjectDatabase", lambda weaviate_settings: UnavailableSubjectDatabase())
    assert run_subjects(monkeypatch) == 1
    error = capsys.readouterr().err
    assert "Weaviate does not answer over REST at 127.0.0.1:8080" in error
    assert "Run: make weaviate-up" in error


def test_main_subjects_fails_on_a_missing_collection_before_any_model_call(project, monkeypatch, capsys):
    run = StubbedSubjectRun(monkeypatch, StubSubjectDatabase(SUBJECT_MISSING), FailingEmbeddingStrategy())
    assert run_subjects(monkeypatch) == 1
    assert capsys.readouterr().err == (
        f"{SUBJECT_MISSING.message}\nRun: uv run migrate subjects --weaviate-collection TestOtherSubject\n"
    )
    assert run.database.log == []


def test_main_subjects_fails_on_a_missing_production_collection_with_its_hint(project, monkeypatch, capsys):
    missing = CollectionState(PRODUCTION_SUBJECT_COLLECTION_NAME, CollectionStateKind.MISSING, ())
    run = StubbedSubjectRun(monkeypatch, StubSubjectDatabase(missing), FailingEmbeddingStrategy())
    monkeypatch.setattr(sys, "stdin", StubTerminalInput("yes\n"))
    assert run_main_with_arguments(
        monkeypatch, "subjects", "--weaviate-collection", PRODUCTION_SUBJECT_COLLECTION_NAME
    ) == 1
    assert capsys.readouterr().err.endswith(f"{missing.message}\nRun: uv run migrate subjects\n")
    assert run.database.log == []


def test_main_subjects_fails_on_a_differing_collection_before_any_model_call(project, monkeypatch, capsys):
    run = StubbedSubjectRun(monkeypatch, StubSubjectDatabase(SUBJECT_DIFFERING), FailingEmbeddingStrategy())
    assert run_subjects(monkeypatch) == 1
    assert capsys.readouterr().err == (
        f"{SUBJECT_DIFFERING.message}\n{differing_collection_note(CollectionKind.SUBJECTS, SUBJECT_COLLECTION_NAME)}\n"
    )
    assert run.database.log == []


def test_main_subjects_refuses_a_collection_that_already_holds_subjects_before_any_model_call(
    project, monkeypatch, capsys
):
    run = StubbedSubjectRun(monkeypatch, StubSubjectDatabase(held_count=9), FailingEmbeddingStrategy())
    assert run_subjects(monkeypatch) == 1
    assert capsys.readouterr().err == (
        "collection TestOtherSubject already holds 9 subjects; ingest subjects fills only an empty collection\n"
        'Run "uv run migrate subjects --recreate --weaviate-collection TestOtherSubject" first, '
        'then "uv run ingest subjects --weaviate-collection TestOtherSubject".\n'
    )
    assert run.database.log == ["count_subjects"]


def test_main_subjects_fills_the_production_collection_after_yes(project, monkeypatch, capsys):
    production_state = CollectionState(PRODUCTION_SUBJECT_COLLECTION_NAME, CollectionStateKind.MATCHING, ())
    run = StubbedSubjectRun(monkeypatch, StubSubjectDatabase(production_state))
    monkeypatch.setattr(sys, "stdin", StubTerminalInput("yes\n"))
    assert run_main_with_arguments(
        monkeypatch, "subjects", "--weaviate-collection", PRODUCTION_SUBJECT_COLLECTION_NAME
    ) == 0
    assert run.collection_names == [PRODUCTION_SUBJECT_COLLECTION_NAME]
    assert run.database.log == ["count_subjects", "insert_subjects", "count_subjects"]
    assert "This is the production collection NovaOpsSubject. Are you sure? (yes/no)" in capsys.readouterr().err


@pytest.mark.parametrize("production_collection_name", [PRODUCTION_SUBJECT_COLLECTION_NAME, PRODUCTION_COLLECTION_NAME])
@pytest.mark.parametrize("stdin", [StubTerminalInput("no\n"), StubTerminalInput(""), io.StringIO("yes\n")])
def test_main_subjects_changes_nothing_in_a_production_collection_without_yes(
    project, monkeypatch, capsys, stdin, production_collection_name
):
    run = StubbedSubjectRun(monkeypatch, StubSubjectDatabase(), FailingEmbeddingStrategy())
    monkeypatch.delenv(SECRET_NAME)  # the question comes before the secrets
    monkeypatch.setattr(sys, "stdin", stdin)
    assert run_main_with_arguments(monkeypatch, "subjects", "--weaviate-collection", production_collection_name) == 1
    assert "not confirmed; nothing was changed" in capsys.readouterr().err
    assert run.collection_names == []


def test_main_subjects_on_the_production_chunk_collection_asks_and_then_finds_it_differing(
    project, monkeypatch, capsys
):
    chunk_collection_state = CollectionState(
        PRODUCTION_COLLECTION_NAME, CollectionStateKind.DIFFERING, ("vector 'subject' is missing",)
    )
    run = StubbedSubjectRun(monkeypatch, StubSubjectDatabase(chunk_collection_state), FailingEmbeddingStrategy())
    monkeypatch.setattr(sys, "stdin", StubTerminalInput("yes\n"))
    assert run_main_with_arguments(monkeypatch, "subjects", "--weaviate-collection", PRODUCTION_COLLECTION_NAME) == 1
    error = capsys.readouterr().err
    assert "This is the production collection NovaOpsChunk. Are you sure? (yes/no)" in error
    assert chunk_collection_state.message in error
    assert run.collection_names == [PRODUCTION_COLLECTION_NAME]
    assert run.database.log == []


def test_main_subjects_leaves_the_collection_unchanged_when_the_embedding_fails(project, monkeypatch, capsys):
    run = StubbedSubjectRun(monkeypatch, StubSubjectDatabase(), FailingEmbeddingStrategy())
    assert run_subjects(monkeypatch) == 1
    assert capsys.readouterr().err == "OpenAI: the model is not available\nThe collection was not changed.\n"
    assert run.database.log == ["count_subjects"]


def test_main_subjects_leaves_the_collection_unchanged_for_a_broken_subject_file(project, monkeypatch, capsys):
    run = StubbedSubjectRun(monkeypatch, StubSubjectDatabase(), FailingEmbeddingStrategy())
    subject_file = project / "data" / "subjects.json"
    subject_file.write_text("[]")
    assert run_subjects(monkeypatch) == 1
    assert capsys.readouterr().err == (
        f"ingest: {subject_file}: the list of subjects is empty\nThe collection was not changed.\n"
    )
    assert run.database.log == ["count_subjects"]


def test_main_subjects_reports_the_refill_when_the_insert_is_refused(project, monkeypatch, capsys):
    StubbedSubjectRun(monkeypatch, RefusingSubjectDatabase())
    assert run_subjects(monkeypatch) == 1
    error = capsys.readouterr().err
    assert error.startswith("ingest: the subjects were not fully inserted: Weaviate refused 1 of 9 subjects")
    assert error.endswith(f"{SUBJECT_REFILL}\n")
    assert "was not changed" not in error


def test_main_subjects_reports_the_refill_when_the_count_differs(project, monkeypatch, capsys):
    StubbedSubjectRun(monkeypatch, MiscountingSubjectDatabase())
    assert run_subjects(monkeypatch) == 1
    assert capsys.readouterr().err == (
        f"ingest: the collection holds 8 subjects, but 9 were inserted. {SUBJECT_REFILL}\n"
    )
