"""Tests of the command ingest, with stubs in place of ChunkDatabase, SubjectDatabase, the OpenAI client and the
strategies."""

import io
import json
import shutil
import sys
from pathlib import Path
from types import SimpleNamespace

import anyio
import openai
import pytest

import rag_advanced.ingest.main as ingest_main
from rag_advanced.db.chunk_database import ChunksRefusedError
from rag_advanced.db.collection_definition import (
    Audience,
    CollectionKind,
    CollectionState,
    CollectionStateKind,
    FoundSubject,
)
from rag_advanced.db.collection_hints import differing_collection_note, incomplete_collection_hint
from rag_advanced.db.subject_database import SubjectsRefusedError
from rag_advanced.db.weaviate_database import DatabaseUnavailableError
from rag_advanced.ingest.ingest_pipeline.collector.subject_insertion_collector_handler import SubjectIngestResult
from rag_advanced.ingest.ingest_pipeline.processors.chunking.strategy.chunking_strategy import ChunkingStrategy
from rag_advanced.ingest.ingest_pipeline.processors.embedding.strategy.embedding_strategy import EmbeddingStrategy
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

SUBJECT_COLLECTION_NAME = "TestOtherSubject"
PRODUCTION_SUBJECT_COLLECTION_NAME = "NovaOpsSubject"
SUBJECT_MATCHING = CollectionState(SUBJECT_COLLECTION_NAME, CollectionStateKind.MATCHING, ())
SUBJECT_MISSING = CollectionState(SUBJECT_COLLECTION_NAME, CollectionStateKind.MISSING, ())
SUBJECT_DIFFERING = CollectionState(
    SUBJECT_COLLECTION_NAME,
    CollectionStateKind.DIFFERING,
    ("vector 'subject': index_type is 'hnsw', the definition has 'flat'",),
)
# The subject collection that ingest chunks reads: the one of settings.toml, which no parameter of it changes.
TAGGING_SUBJECTS_MATCHING = CollectionState(PRODUCTION_SUBJECT_COLLECTION_NAME, CollectionStateKind.MATCHING, ())
# What the stub search of the subject collection answers for a chunk, unless its length has an answer of its own.
FOUND_SUBJECTS = (
    FoundSubject("careers_titles_and_promotions", 0.52),
    FoundSubject("severance_and_termination", 0.47),
    FoundSubject("managing_people", 0.44),
    FoundSubject("pay_and_benefits", 0.30),
)
# What it answers for the chunk "Promotion cycles run twice per year.", of length 36.
OTHER_FOUND_SUBJECTS = (
    FoundSubject("pay_and_benefits", 0.50),
    FoundSubject("careers_titles_and_promotions", 0.49),
    FoundSubject("managing_people", 0.47),
    FoundSubject("severance_and_termination", 0.30),
)
PROMOTION_CYCLES_LENGTH = 36.0
CHUNK_REFILL = (
    'Run "uv run migrate chunks --recreate --weaviate-collection TestOtherChunk" first, '
    'then "uv run ingest chunks --weaviate-collection TestOtherChunk".'
)
SUBJECT_REFILL = (
    'The collection may be incomplete; run "uv run migrate subjects --recreate --weaviate-collection '
    'TestOtherSubject" first, then "uv run ingest subjects --weaviate-collection TestOtherSubject".'
)

PROMOTION = "# Promotion\n\nPromotion cycles run twice per year.\n\nA promotion follows calibration.\n"
SEVERANCE = "# Severance\n\nSeverance depends on tenure.\n"


class StubChunkDatabase:
    """Stands in for ChunkDatabase: returns the given state and counts the chunks it holds before the run and those
    inserted; records the operations in `log` and the chunks in `records`."""

    def __init__(self, state: CollectionState = MATCHING, held_count: int = 0) -> None:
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

    def insert_chunks(self, chunks) -> None:
        self.log.append("insert_chunks")
        self.records.extend(chunks)

    def count_chunks(self) -> int:
        self.log.append("count_chunks")
        return self.held_count + len(self.records)


class RefusingChunkDatabase(StubChunkDatabase):
    """Refuses one chunk of every insert."""

    def insert_chunks(self, chunks) -> None:
        self.log.append("insert_chunks")
        raise ChunksRefusedError(1, len(chunks), "vector lengths differ")


class MiscountingChunkDatabase(StubChunkDatabase):
    """Counts one chunk fewer than were inserted."""

    def count_chunks(self) -> int:
        self.log.append("count_chunks")
        return max(len(self.records) - 1, 0)


class UnavailableChunkDatabase:
    """Stands in for ChunkDatabase when Weaviate does not answer over REST."""

    def __enter__(self):
        raise DatabaseUnavailableError("REST", "127.0.0.1", 8080, "connection refused")

    def __exit__(self, *exc_info):
        return None


class StubSubjectDatabase:
    """Stands in for SubjectDatabase: returns the given state and counts the subjects it holds before the run and
    those inserted; answers a search with the subjects of `found_subjects_by_length` for the first element of its
    vector, which the stub embedding makes the length of the text, and with `found_subjects` for any other. Records
    the operations in `log`, the subjects in `records` and each search in `requests` as (vector, limit)."""

    def __init__(
        self,
        state: CollectionState = SUBJECT_MATCHING,
        held_count: int = 0,
        found_subjects: tuple[FoundSubject, ...] = FOUND_SUBJECTS,
        found_subjects_by_length: dict[float, tuple[FoundSubject, ...]] | None = None,
    ) -> None:
        self.state = state
        self.held_count = held_count
        self.found_subjects = found_subjects
        self.found_subjects_by_length = found_subjects_by_length or {}
        self.log: list[str] = []
        self.records: list = []
        self.requests: list = []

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

    def search_by_vector(self, vector, limit: int) -> list[FoundSubject]:
        self.requests.append((tuple(vector), limit))
        return list(self.found_subjects_by_length.get(vector[0], self.found_subjects))


def tagging_subject_database(**changes) -> StubSubjectDatabase:
    """The subject collection of a chunk run: the production one, matching, holding the four subjects it finds; the
    chunk of length 36 finds them in another order."""
    return StubSubjectDatabase(
        **{
            "state": TAGGING_SUBJECTS_MATCHING,
            "held_count": len(FOUND_SUBJECTS),
            "found_subjects_by_length": {PROMOTION_CYCLES_LENGTH: OTHER_FOUND_SUBJECTS},
            **changes,
        }
    )


class FailingSubjectSearchDatabase(StubSubjectDatabase):
    """Fails every search."""

    def search_by_vector(self, vector, limit: int) -> list[FoundSubject]:
        raise RuntimeError("the search failed")


class StubOpenAIClient:
    """Stands in for the OpenAI client; the stub strategies never use it."""

    def __enter__(self):
        return self

    def __exit__(self, *exc_info):
        return None


class StubChunkingStrategy(ChunkingStrategy):
    """Cuts a text at its blank lines."""

    def chunk(self, document_text: str) -> list[str]:
        return document_text.split("\n\n")


class EmptyChunkingStrategy(ChunkingStrategy):
    """Gives no chunk for any text."""

    def chunk(self, document_text: str) -> list[str]:
        return []


class StubEmbeddingStrategy(EmbeddingStrategy):
    def embed(self, text: str) -> tuple[float, ...]:
        return (float(len(text)), 1.0)


class FailingEmbeddingStrategy(EmbeddingStrategy):
    def embed(self, text: str) -> tuple[float, ...]:
        raise openai.OpenAIError("the model is not available")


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
    """Replaces ChunkDatabase, SubjectDatabase, the OpenAI client and the two factories of ingest/main.py; records
    what they get."""

    def __init__(
        self,
        monkeypatch,
        database,
        subject_database: StubSubjectDatabase | None = None,
        embedding_strategy: EmbeddingStrategy | None = None,
        chunking_strategy: ChunkingStrategy | None = None,
    ) -> None:
        self.database = database
        self.subject_database = subject_database or tagging_subject_database()
        self.chunking_settings: list = []
        self.collection_names: list[str] = []
        self.subject_collection_names: list[str] = []
        self._chunking_strategy = chunking_strategy or StubChunkingStrategy()
        strategy = embedding_strategy or StubEmbeddingStrategy()
        monkeypatch.setattr(ingest_main, "ChunkDatabase", self._open_database)
        monkeypatch.setattr(ingest_main, "SubjectDatabase", self._open_subject_database)
        monkeypatch.setattr(ingest_main, "OpenAIClient", StubOpenAIClient)
        monkeypatch.setattr(ingest_main, "ChunkingStrategyFactory", SimpleNamespace(create=self._create_chunking_strategy))
        monkeypatch.setattr(
            ingest_main, "EmbeddingStrategyFactory", SimpleNamespace(create=lambda settings, openai_client: strategy)
        )

    def _open_database(self, weaviate_settings):
        self.collection_names.append(weaviate_settings.collections.chunks)
        return self.database

    def _open_subject_database(self, weaviate_settings):
        self.subject_collection_names.append(weaviate_settings.collections.subjects)
        return self.subject_database

    def _create_chunking_strategy(self, settings) -> ChunkingStrategy:
        self.chunking_settings.append(settings.ingest.chunking.fixed_size)
        return self._chunking_strategy


def run_main(monkeypatch, *arguments: str) -> int:
    """Run ingest chunks into the collection of the tests, COLLECTION_NAME, with the given arguments."""
    return run_main_with_arguments(monkeypatch, "chunks", "--weaviate-collection", COLLECTION_NAME, *arguments)


def run_main_with_arguments(monkeypatch, *arguments: str) -> int:
    monkeypatch.setattr(sys, "argv", ["ingest", *arguments])
    return main()


def test_create_ingest_pipeline_run_inserts_every_chunk_with_its_own_subjects_and_counts(project):
    database = StubChunkDatabase()
    subject_database = tagging_subject_database()
    settings = load_settings(project)
    pipeline = create_ingest_pipeline(
        settings, database, subject_database, 4, StubChunkingStrategy(), StubEmbeddingStrategy()
    )
    result = anyio.run(pipeline.run)
    assert database.log == ["insert_chunks", "count_chunks"]
    assert [(record.source, record.text) for record in database.records] == [
        ("handbook/severance.md", "# Severance"),
        ("handbook/severance.md", "Severance depends on tenure.\n"),
        ("manager_playbook/promotion.md", "# Promotion"),
        ("manager_playbook/promotion.md", "Promotion cycles run twice per year."),
        ("manager_playbook/promotion.md", "A promotion follows calibration.\n"),
    ]
    promotion_record = database.records[2]
    assert promotion_record.audience is Audience.MANAGER
    assert promotion_record.vector == (float(len("# Promotion")), 1.0)
    # One search per chunk, with the chunk's own vector; the documents may be tagged in any order.
    assert sorted(subject_database.requests) == sorted(
        [((11.0, 1.0), 4), ((29.0, 1.0), 4), ((11.0, 1.0), 4), ((36.0, 1.0), 4), ((33.0, 1.0), 4)]
    )
    # Δ 0.04 and the minimum 2: the sector of 0.52 holds one subject and is filled up with the next; the sector of
    # 0.50 holds three (0.50 - 0.04 = 0.46).
    assert [record.subjects for record in database.records] == [
        ("careers_titles_and_promotions", "severance_and_termination"),
        ("careers_titles_and_promotions", "severance_and_termination"),
        ("careers_titles_and_promotions", "severance_and_termination"),
        ("pay_and_benefits", "careers_titles_and_promotions", "managing_people"),
        ("careers_titles_and_promotions", "severance_and_termination"),
    ]
    assert [(report.metadata.source, report.chunk_count) for report in result.documents] == [
        ("handbook/severance.md", 2),
        ("manager_playbook/promotion.md", 3),
    ]
    assert result.chunk_count == 5


def test_main_prints_the_parameters_and_the_report(project, monkeypatch, capsys):
    run = StubbedRun(monkeypatch, StubChunkDatabase())
    assert run_main(monkeypatch) == 0
    output = capsys.readouterr()
    assert output.out.splitlines() == [
        f"source     {load_settings(project).ingest.defaults.source}",
        "strategy   fixed_size: tokenizer='word', chunk_size=250, chunk_overlap=50",
        "embedding  text-embedding-3-large",
        "tagging    each chunk by vector from NovaOpsSubject: tagging_sector=0.04, tagging_min_subjects=2",
        # The subjects column is padded to the promotion document's 99 characters: 39 spaces, then the 2 between
        # columns.
        "handbook/severance.md          all      2024-08-05  careers_titles_and_promotions 2, "
        "severance_and_termination 2" + " " * 41 + "2 chunks",
        "manager_playbook/promotion.md  manager  2024-08-05  careers_titles_and_promotions 3, "
        "severance_and_termination 2, managing_people 1, pay_and_benefits 1  3 chunks",
        "subjects per chunk: 2.20 on average, 2 to 3",
        "wrote 5 chunks of 2 documents to TestOtherChunk",
    ]
    assert output.err == ""
    assert SECRET_VALUE not in output.out
    assert run.database.log == ["count_chunks", "insert_chunks", "count_chunks"]
    assert run.subject_database.log == ["count_subjects"]


def test_main_passes_the_given_levers_to_the_vector_tagging(project, monkeypatch, capsys):
    StubbedRun(monkeypatch, StubChunkDatabase())
    assert run_main(monkeypatch, "--tagging-sector", "0.1", "--tagging-min-subjects", "1") == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines[3] == "tagging    each chunk by vector from NovaOpsSubject: tagging_sector=0.1, tagging_min_subjects=1"
    # 0.52 - 0.1 = 0.42 keeps three subjects of each severance chunk; the defaults keep two.
    assert " ".join(lines[4].split()) == (
        "handbook/severance.md all 2024-08-05 careers_titles_and_promotions 2, managing_people 2, "
        "severance_and_termination 2 2 chunks"
    )


def test_main_passes_a_given_chunk_size_to_the_chunking_strategy(project, monkeypatch):
    run = StubbedRun(monkeypatch, StubChunkDatabase())
    assert run_main(monkeypatch, "--chunk-size", "100") == 0
    assert [settings.chunk_size for settings in run.chunking_settings] == [100]


def test_main_refuses_a_key_of_the_strategy_not_chosen(project, monkeypatch, capsys):
    run = StubbedRun(monkeypatch, StubChunkDatabase())
    assert run_main(monkeypatch, "--strategy", "fixed_size", "--min-sentences-per-chunk", "2") == 1
    error = capsys.readouterr().err
    assert error.startswith("settings: ")
    assert "min_sentences_per_chunk" in error
    assert "Extra inputs are not permitted" in error
    assert run.database.log == []


def test_main_refuses_a_tagging_minimum_out_of_range_in_the_settings(project, monkeypatch, capsys):
    run = StubbedRun(monkeypatch, StubChunkDatabase())
    assert run_main(monkeypatch, "--tagging-min-subjects", "0") == 1
    error = capsys.readouterr().err
    assert error.startswith("settings: ")
    assert "tagging_min_subjects" in error
    assert run.collection_names == []


def test_main_refuses_a_tagging_minimum_that_is_not_a_whole_number_on_the_command_line(project, monkeypatch, capsys):
    run = StubbedRun(monkeypatch, StubChunkDatabase())
    with pytest.raises(SystemExit) as caught:
        run_main(monkeypatch, "--tagging-min-subjects", "2.5")
    assert caught.value.code == 2
    error = capsys.readouterr().err
    assert "--tagging-min-subjects" in error
    assert "settings:" not in error
    assert run.collection_names == []


def test_main_fails_without_a_settings_file(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    assert run_main(monkeypatch) == 1
    assert capsys.readouterr().err.startswith("settings: settings.toml was not found")


def test_main_fails_without_the_secret_and_shows_only_its_name(project, monkeypatch, capsys):
    run = StubbedRun(monkeypatch, StubChunkDatabase())
    monkeypatch.delenv(SECRET_NAME)
    assert run_main(monkeypatch) == 1
    error = capsys.readouterr().err
    assert error.startswith("secrets: ")
    assert SECRET_NAME in error
    assert "Copy .env.example to .env and fill it in." in error
    assert run.database.log == []


def test_main_fails_on_a_missing_collection_before_any_model_call(project, monkeypatch, capsys):
    run = StubbedRun(monkeypatch, StubChunkDatabase(MISSING), embedding_strategy=FailingEmbeddingStrategy())
    assert run_main(monkeypatch) == 1
    assert capsys.readouterr().err == (
        f"{MISSING.message}\nRun: uv run migrate chunks --weaviate-collection TestOtherChunk\n"
    )
    assert run.database.log == []
    assert run.subject_database.log == []
    assert run.chunking_settings == []


def test_main_fails_on_a_differing_collection_before_any_model_call(project, monkeypatch, capsys):
    run = StubbedRun(monkeypatch, StubChunkDatabase(DIFFERING), embedding_strategy=FailingEmbeddingStrategy())
    assert run_main(monkeypatch) == 1
    assert capsys.readouterr().err == (
        f"{DIFFERING.message}\n{differing_collection_note(CollectionKind.CHUNKS, COLLECTION_NAME)}\n"
    )
    assert run.database.log == []


def test_main_refuses_a_collection_that_already_holds_chunks_before_any_model_call(project, monkeypatch, capsys):
    run = StubbedRun(monkeypatch, StubChunkDatabase(held_count=388), embedding_strategy=FailingEmbeddingStrategy())
    assert run_main(monkeypatch) == 1
    assert capsys.readouterr().err == (
        "collection TestOtherChunk already holds 388 chunks; ingest chunks fills only an empty collection\n"
        f"{CHUNK_REFILL}\n"
    )
    assert run.database.log == ["count_chunks"]
    assert run.subject_database.log == []
    assert run.chunking_settings == []


def test_main_fails_on_a_missing_subject_collection_before_any_model_call(project, monkeypatch, capsys):
    missing = CollectionState(PRODUCTION_SUBJECT_COLLECTION_NAME, CollectionStateKind.MISSING, ())
    run = StubbedRun(
        monkeypatch,
        StubChunkDatabase(),
        tagging_subject_database(state=missing),
        embedding_strategy=FailingEmbeddingStrategy(),
    )
    assert run_main(monkeypatch) == 1
    assert capsys.readouterr().err == f"{missing.message}\nRun: uv run migrate subjects\n"
    assert run.database.log == ["count_chunks"]
    assert run.subject_database.log == []
    assert run.chunking_settings == []


def test_main_fails_on_a_differing_subject_collection_before_any_model_call(project, monkeypatch, capsys):
    differing = CollectionState(
        PRODUCTION_SUBJECT_COLLECTION_NAME, CollectionStateKind.DIFFERING, ("vector 'subject' is missing",)
    )
    run = StubbedRun(
        monkeypatch,
        StubChunkDatabase(),
        tagging_subject_database(state=differing),
        embedding_strategy=FailingEmbeddingStrategy(),
    )
    assert run_main(monkeypatch) == 1
    assert capsys.readouterr().err == (
        f"{differing.message}\n{differing_collection_note(CollectionKind.SUBJECTS, PRODUCTION_SUBJECT_COLLECTION_NAME)}\n"
    )
    assert run.subject_database.log == []


def test_main_fails_on_an_empty_subject_collection_before_any_model_call(project, monkeypatch, capsys):
    run = StubbedRun(
        monkeypatch,
        StubChunkDatabase(),
        tagging_subject_database(held_count=0),
        embedding_strategy=FailingEmbeddingStrategy(),
    )
    assert run_main(monkeypatch) == 1
    assert capsys.readouterr().err == (
        "subject collection NovaOpsSubject holds no subjects; ingest chunks takes from it the subjects nearest to "
        "each chunk\nRun: uv run ingest subjects --weaviate-collection NovaOpsSubject\n"
    )
    assert run.database.log == ["count_chunks"]
    assert run.subject_database.log == ["count_subjects"]
    assert run.subject_database.requests == []
    assert run.chunking_settings == []


def test_main_passes_the_given_collection_to_chunk_database_and_reads_the_subject_collection_of_the_settings(
    project, monkeypatch
):
    run = StubbedRun(monkeypatch, StubChunkDatabase())
    assert run_main(monkeypatch) == 0
    assert run.collection_names == [COLLECTION_NAME]
    assert run.subject_collection_names == [PRODUCTION_SUBJECT_COLLECTION_NAME]


def test_main_refuses_to_run_without_a_collection_before_the_settings_are_read(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)  # no settings.toml here: the refusal comes first
    assert run_main_with_arguments(monkeypatch, "chunks") == 1
    error = capsys.readouterr().err
    assert "--weaviate-collection is required" in error
    assert "settings" not in error


def test_main_fills_the_production_collection_after_yes(project, monkeypatch, capsys):
    production_state = CollectionState(PRODUCTION_COLLECTION_NAME, CollectionStateKind.MATCHING, ())
    run = StubbedRun(monkeypatch, StubChunkDatabase(production_state))
    monkeypatch.setattr(sys, "stdin", StubTerminalInput("yes\n"))
    assert run_main_with_arguments(monkeypatch, "chunks", "--weaviate-collection", PRODUCTION_COLLECTION_NAME) == 0
    assert run.collection_names == [PRODUCTION_COLLECTION_NAME]
    assert run.database.log == ["count_chunks", "insert_chunks", "count_chunks"]
    assert "This is the production collection NovaOpsChunk. Are you sure? (yes/no)" in capsys.readouterr().err


@pytest.mark.parametrize("stdin", [StubTerminalInput("no\n"), StubTerminalInput(""), io.StringIO("yes\n")])
def test_main_changes_nothing_in_the_production_collection_without_yes(project, monkeypatch, capsys, stdin):
    run = StubbedRun(monkeypatch, StubChunkDatabase(), embedding_strategy=FailingEmbeddingStrategy())
    monkeypatch.delenv(SECRET_NAME)  # the question comes before the secrets
    monkeypatch.setattr(sys, "stdin", stdin)
    assert run_main_with_arguments(monkeypatch, "chunks", "--weaviate-collection", PRODUCTION_COLLECTION_NAME) == 1
    assert "not confirmed; nothing was changed" in capsys.readouterr().err
    assert run.collection_names == []
    assert run.database.log == []


def test_main_fails_when_weaviate_does_not_answer(project, monkeypatch, capsys):
    StubbedRun(monkeypatch, StubChunkDatabase())
    monkeypatch.setattr(ingest_main, "ChunkDatabase", lambda weaviate_settings: UnavailableChunkDatabase())
    assert run_main(monkeypatch) == 1
    error = capsys.readouterr().err
    assert "Weaviate does not answer over REST at 127.0.0.1:8080" in error
    assert "Run: make weaviate-up" in error


def test_main_leaves_the_collection_unchanged_when_the_embedding_fails(project, monkeypatch, capsys):
    run = StubbedRun(monkeypatch, StubChunkDatabase(), embedding_strategy=FailingEmbeddingStrategy())
    assert run_main(monkeypatch) == 1
    assert capsys.readouterr().err == "OpenAI: the model is not available\nThe collection was not changed.\n"
    assert run.database.log == ["count_chunks"]


def test_main_leaves_the_collection_unchanged_when_the_subject_search_fails(project, monkeypatch, capsys):
    run = StubbedRun(
        monkeypatch, StubChunkDatabase(), FailingSubjectSearchDatabase(TAGGING_SUBJECTS_MATCHING, held_count=4)
    )
    assert run_main(monkeypatch) == 1
    assert capsys.readouterr().err == "ingest: the search failed\nThe collection was not changed.\n"
    assert run.database.log == ["count_chunks"]


def test_main_leaves_the_collection_unchanged_when_the_search_finds_no_subject_for_a_chunk(project, monkeypatch, capsys):
    run = StubbedRun(
        monkeypatch,
        StubChunkDatabase(),
        tagging_subject_database(found_subjects_by_length={PROMOTION_CYCLES_LENGTH: ()}),
    )
    assert run_main(monkeypatch) == 1
    assert capsys.readouterr().err == (
        "ingest: manager_playbook/promotion.md, chunk 2: the subject collection returned no subject\n"
        "The collection was not changed.\n"
    )
    assert run.database.log == ["count_chunks"]


def test_main_leaves_the_collection_unchanged_for_a_document_without_a_chunk(project, monkeypatch, capsys):
    run = StubbedRun(monkeypatch, StubChunkDatabase(), chunking_strategy=EmptyChunkingStrategy())
    assert run_main(monkeypatch) == 1
    assert capsys.readouterr().err == (
        "ingest: handbook/severance.md: no chunk to tag\nThe collection was not changed.\n"
    )
    assert run.database.log == ["count_chunks"]


def test_main_leaves_the_collection_unchanged_for_a_broken_document(project, monkeypatch, capsys):
    run = StubbedRun(monkeypatch, StubChunkDatabase())
    write_document(project, "handbook", "broken.md", "everyone", SEVERANCE)
    assert run_main(monkeypatch) == 1
    assert capsys.readouterr().err == (
        "ingest: handbook/broken.md: audience 'everyone' is not one of all, manager\n"
        "The collection was not changed.\n"
    )
    assert run.database.log == ["count_chunks"]


def test_main_reports_the_refill_when_the_insert_is_refused(project, monkeypatch, capsys):
    StubbedRun(monkeypatch, RefusingChunkDatabase())
    assert run_main(monkeypatch) == 1
    error = capsys.readouterr().err
    assert error.startswith("ingest: the chunks were not fully inserted: Weaviate refused 1 of 5 chunks")
    assert error.endswith(f"{incomplete_collection_hint(CollectionKind.CHUNKS, COLLECTION_NAME)}\n")
    assert "was not changed" not in error


def test_main_reports_the_refill_when_the_count_differs(project, monkeypatch, capsys):
    StubbedRun(monkeypatch, MiscountingChunkDatabase())
    assert run_main(monkeypatch) == 1
    assert capsys.readouterr().err == (
        "ingest: the collection holds 4 chunks, but 5 were inserted. "
        f"{incomplete_collection_hint(CollectionKind.CHUNKS, COLLECTION_NAME)}\n"
    )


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
        ("subjects", "--weaviate-collection", COLLECTION_NAME, "--tagging-sector", "0.1"),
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
        (
            "chunks",
            [
                "--weaviate-collection",
                "--source",
                "--strategy",
                "--chunk-size",
                "--include-delim",
                "--tagging-sector",
                "--tagging-min-subjects",
            ],
            [],
        ),
        (
            "subjects",
            ["--weaviate-collection", "--source"],
            ["--strategy", "--chunk-size", "--tokenizer", "--tagging-sector", "--tagging-min-subjects"],
        ),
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


def test_main_help_of_chunks_gives_the_tagging_levers_of_a_chunk(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    with pytest.raises(SystemExit) as caught:
        run_main_with_arguments(monkeypatch, "chunks", "--help")
    assert caught.value.code == 0
    # argparse wraps the help to the width of the terminal; the words stay in their order.
    help_text = " ".join(capsys.readouterr().out.split())
    assert (
        "Fill an empty chunk collection with the chunked and embedded documents of the corpora, each chunk tagged by "
        "vector with the subjects of the subject collection."
    ) in help_text
    assert "a chunk takes the subjects within this similarity of its best one; 0 or more ([ingest.defaults])" in help_text
    assert "subjects of a chunk at least; 1 or more ([ingest.defaults])" in help_text


# --- ingest subjects --------------------------------------------------------------------------------------------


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


class StubbedSubjectRun:
    """Replaces SubjectDatabase, the OpenAI client and the embedding factory of ingest/main.py; records the collection
    names. ChunkDatabase fails the test when called."""

    def __init__(self, monkeypatch, database, embedding_strategy: EmbeddingStrategy | None = None) -> None:
        self.database = database
        self.collection_names: list[str] = []
        strategy = embedding_strategy or StubEmbeddingStrategy()
        monkeypatch.setattr(ingest_main, "SubjectDatabase", self._open_database)
        monkeypatch.setattr(ingest_main, "ChunkDatabase", fail_when_called)
        monkeypatch.setattr(ingest_main, "OpenAIClient", StubOpenAIClient)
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
    subject_names = [item["name"] for item in json.loads(settings.ingest.defaults.subjects_source.read_text())]
    assert database.log == ["insert_subjects", "count_subjects"]
    assert [record.name for record in database.records] == subject_names
    assert database.records[0].vector == (float(len("pay and benefits: " + database.records[0].description)), 1.0)
    assert result.subject_count == 9
    assert [entry.name for entry in result.subjects] == subject_names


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
