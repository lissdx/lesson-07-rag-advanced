"""Tests of the command eval, with stubs in place of both databases, the OpenAI client, the strategies and the
judges."""

import json
import shutil
import sys
from dataclasses import replace
from datetime import date
from pathlib import Path

import openai
import pytest

import evals.main as eval_main
from evals.judging.completeness.completeness_judge import CompletenessJudge
from evals.judging.completeness.strategy.completeness_judging_strategy import CompletenessJudgingStrategy
from evals.judging.context_relevance.context_relevance_judge import ContextRelevanceJudge
from evals.judging.context_relevance.strategy.context_relevance_judging_strategy import (
    ContextRelevanceJudgingStrategy,
)
from evals.judging.faithfulness.faithfulness_judge import FaithfulnessJudge
from evals.judging.faithfulness.strategy.faithfulness_judging_strategy import FaithfulnessJudgingStrategy
from evals.judging.refusal.refusal_checker import RefusalChecker
from evals.judging.refusal.strategy.refusal_checking_strategy import RefusalCheckingStrategy
from evals.judging.verdicts import ClaimVerdict, ItemVerdict, RefusalVerdict
from evals.main import AnswerJudges
from evals.results_file import read_results_file
import rag_advanced.query.main as query_main
from rag_advanced.db.collection_definition import (
    Audience,
    CollectionKind,
    CollectionState,
    CollectionStateKind,
    FoundChunk,
    FoundSubject,
)
from rag_advanced.db.collection_hints import differing_collection_note
from rag_advanced.db.weaviate_database import DatabaseUnavailableError
from rag_advanced.query.main import CheckedSubjectCollection, QueryStrategies
from rag_advanced.query.query_pipeline.processors.answering.strategy.answering_strategy import AnsweringStrategy
from rag_advanced.query.query_pipeline.processors.query_embedding.strategy.query_embedding_strategy import (
    QueryEmbeddingStrategy,
)
from rag_advanced.query.query_pipeline.processors.reranking.strategy.reranking_strategy import RerankingStrategy
from rag_advanced.query.query_pipeline.processors.retrieval.strategy.vector_retrieval_strategy import (
    VectorRetrievalStrategy,
)
from rag_advanced.query.query_pipeline.processors.rewriting.strategy.query_rewriting_strategy import (
    QueryRewritingStrategy,
)

REPOSITORY_ROOT = Path(__file__).parents[2]
SECRET_NAME = "OPENAI_API_KEY"
SECRET_VALUE = "test-value-of-the-secret"
SUBJECT = "severance_and_termination"
# What a search of the subject collection finds for every question: the sector of 0.04 holds SUBJECT only, and the
# default minimum of 2 adds pay_and_benefits.
FOUND_SUBJECTS = (FoundSubject(SUBJECT, 0.52), FoundSubject("pay_and_benefits", 0.30))


def collection_state(kind: CollectionStateKind, name: str = "NovaOpsChunk") -> CollectionState:
    return CollectionState(name, kind, ("property 'subjects' is missing",) if kind is CollectionStateKind.DIFFERING else ())


SUBJECTS_MISSING = collection_state(CollectionStateKind.MISSING, "NovaOpsSubject")
SUBJECTS_DIFFERING = collection_state(CollectionStateKind.DIFFERING, "NovaOpsSubject")


def chunk(chunk_id: str, source: str, text: str) -> FoundChunk:
    corpus = source.split("/")[0]
    return FoundChunk(
        chunk_id=chunk_id,
        rank=0,
        text=text,
        source=source,
        corpus=corpus,
        audience=Audience.MANAGER if corpus == "manager_playbook" else Audience.ALL,
        last_updated=date(2024, 8, 5),
        subjects=(SUBJECT,),
    )


SEVERANCE = chunk("uuid-severance", "handbook/severance.md", "Severance is 4 weeks plus 2 weeks per year.")
MOONLIGHTING = chunk("uuid-moonlighting", "handbook/moonlighting.md", "No part-time work for a competitor.")
PROMOTION = chunk("uuid-promotion", "manager_playbook/promotion.md", "The manager owns the promotion case.")

QUESTIONS = [
    {
        "id": "SEV",
        "access_level": "employee",
        "question": "How much severance do I get?",
        "expect_refusal": False,
        "key_facts": ["4 weeks of pay"],
        "expected_source": ["handbook/severance.md"],
        "category": "single_fact",
    },
    {
        "id": "MOON",
        "access_level": "employee",
        "question": "Can I take a part-time job at a competitor?",
        "expect_refusal": False,
        "key_facts": ["No part-time work for a competitor"],
        "expected_source": ["handbook/moonlighting.md"],
        "category": "single_fact",
    },
    {
        "id": "AWS",
        "access_level": "employee",
        "question": "What was the AWS bill?",
        "expect_refusal": True,
        "key_facts": [],
        "expected_source": [],
        "category": "unanswerable",
    },
    {
        "id": "PROMO_MANAGER",
        "access_level": "manager",
        "question": "How do I get a report promoted?",
        "expect_refusal": False,
        "key_facts": ["The manager owns the case"],
        "expected_source": ["manager_playbook/promotion.md"],
        "category": "single_fact",
    },
]


class StubChunkDatabase:
    """Holds three chunks and applies the groups of a search; records the searches in `log`."""

    def __init__(self, state=None, chunks=(SEVERANCE, MOONLIGHTING, PROMOTION), apply_groups=True) -> None:
        self.state = state or collection_state(CollectionStateKind.MATCHING)
        self.chunks = chunks
        self.apply_groups = apply_groups
        self.log: list[str] = []

    def __enter__(self):
        return self

    def __exit__(self, *exc_info):
        return None

    def check_collection(self) -> CollectionState:
        return self.state

    def count_chunks(self) -> int:
        return len(self.chunks)

    def search_by_vector(self, vector, chunk_filter, limit):
        self.log.append("search_by_vector")
        found = [item for item in self.chunks if not self.apply_groups or item.audience in chunk_filter.groups]
        return [replace(item, rank=rank) for rank, item in enumerate(found[:limit], start=1)]


class LostChunkDatabase(StubChunkDatabase):
    """Loses Weaviate at the given search."""

    def __init__(self, lost_at_search: int) -> None:
        super().__init__()
        self.lost_at_search = lost_at_search

    def search_by_vector(self, vector, chunk_filter, limit):
        if len(self.log) + 1 >= self.lost_at_search:
            raise DatabaseUnavailableError("gRPC", "127.0.0.1", 50051, "connection lost")
        return super().search_by_vector(vector, chunk_filter, limit)


class StubSubjectDatabase:
    """Stands in for SubjectDatabase: its state, its subjects, and a search that finds every subject; records the
    searches in `log`."""

    def __init__(self, state=None, found_subjects=FOUND_SUBJECTS) -> None:
        self.state = state or collection_state(CollectionStateKind.MATCHING, "NovaOpsSubject")
        self.found_subjects = found_subjects
        self.log: list[str] = []

    def __enter__(self):
        return self

    def __exit__(self, *exc_info):
        return None

    def check_collection(self) -> CollectionState:
        return self.state

    def count_subjects(self) -> int:
        return len(self.found_subjects)

    def search_by_vector(self, vector, limit):
        self.log.append("search_by_vector")
        return list(self.found_subjects)


class UnavailableChunkDatabase:
    def __enter__(self):
        raise DatabaseUnavailableError("REST", "127.0.0.1", 8080, "connection refused")

    def __exit__(self, *exc_info):
        return None


class StubOpenAIClient:
    """Stands in for the OpenAI client; the stub strategies never use it."""

    def __init__(self, **options) -> None:
        self.options = options

    def __enter__(self):
        return self

    def __exit__(self, *exc_info):
        return None


class StubQueryRewritingStrategy(QueryRewritingStrategy):
    def rewrite(self, question, max_queries):
        return (question,)


class StubQueryEmbeddingStrategy(QueryEmbeddingStrategy):
    def embed(self, text):
        return (1.0, 0.0)


class StubRerankingStrategy(RerankingStrategy):
    def rerank(self, question, candidates, top_k):
        return tuple(item.chunk_id for item in candidates[:top_k])


class StubAnsweringStrategy(AnsweringStrategy):
    """Cites the first kept chunk; for a question about AWS, says the documents do not answer."""

    def answer(self, question, kept_chunks):
        if "AWS" in question or not kept_chunks:
            return "The documents do not answer the question."
        return f"Here is the answer [{kept_chunks[0].source}]."


class MoonlightingFailingAnsweringStrategy(StubAnsweringStrategy):
    def answer(self, question, kept_chunks):
        if "part-time" in question:
            raise openai.OpenAIError("the connection to OpenAI was lost")
        return super().answer(question, kept_chunks)


class StubFaithfulnessJudgingStrategy(FaithfulnessJudgingStrategy):
    def judge(self, answer, kept_chunks):
        return (ClaimVerdict("a claim", True),)


class StubContextRelevanceJudgingStrategy(ContextRelevanceJudgingStrategy):
    def judge(self, question, kept_chunks):
        return tuple(ItemVerdict(position, True) for position in range(len(kept_chunks)))


class StubCompletenessJudgingStrategy(CompletenessJudgingStrategy):
    def judge(self, question, answer, key_facts):
        return tuple(ItemVerdict(position, True) for position in range(len(key_facts)))


class StubRefusalCheckingStrategy(RefusalCheckingStrategy):
    def check(self, question, answer):
        return RefusalVerdict("do not answer" in answer, "a sentence")


class StubbedEval:
    """Replaces both databases, the OpenAI client, create_query_strategies and create_answer_judges; records the
    settings and the checked subject collection each pipeline gets."""

    def __init__(
        self,
        monkeypatch,
        database=None,
        answering: AnsweringStrategy | None = None,
        subject_database: StubSubjectDatabase | None = None,
    ) -> None:
        self.database = database if database is not None else StubChunkDatabase()
        self.subject_database = subject_database if subject_database is not None else StubSubjectDatabase()
        self.answering = answering or StubAnsweringStrategy()
        self.settings = []
        self.collection_names: list[str] = []
        self.checked_subject_collections: list[CheckedSubjectCollection] = []
        self.log: list[str] = []
        monkeypatch.setattr(eval_main, "ChunkDatabase", self._open_database)
        monkeypatch.setattr(eval_main, "SubjectDatabase", lambda weaviate_settings: self.subject_database)
        monkeypatch.setattr(eval_main, "OpenAIClient", StubOpenAIClient)
        monkeypatch.setattr(eval_main, "create_query_strategies", self._create_query_strategies)
        monkeypatch.setattr(eval_main, "create_answer_judges", self._create_answer_judges)
        monkeypatch.setattr(eval_main, "create_query_pipeline", self._create_query_pipeline)

    def _open_database(self, weaviate_settings):
        self.collection_names.append(weaviate_settings.collections.chunks)
        return self.database

    def _create_query_pipeline(self, settings, question_feeder, cited_answer_collector, query_strategies, checked):
        self.checked_subject_collections.append(checked)
        return query_main.create_query_pipeline(
            settings, question_feeder, cited_answer_collector, query_strategies, checked
        )

    def _create_query_strategies(self, settings, openai_client, chunk_database) -> QueryStrategies:
        self.log.append("create_query_strategies")
        self.settings.append(settings)
        return QueryStrategies(
            query_rewriting=StubQueryRewritingStrategy(),
            query_embedding=StubQueryEmbeddingStrategy(),
            retrieval=VectorRetrievalStrategy(chunk_database),
            reranking=StubRerankingStrategy(),
            answering=self.answering,
        )

    def _create_answer_judges(self, settings, openai_client) -> AnswerJudges:
        self.log.append("create_answer_judges")
        return AnswerJudges(
            faithfulness=FaithfulnessJudge(StubFaithfulnessJudgingStrategy()),
            context_relevance=ContextRelevanceJudge(StubContextRelevanceJudgingStrategy()),
            completeness=CompletenessJudge(StubCompletenessJudgingStrategy()),
            refusal=RefusalChecker(StubRefusalCheckingStrategy()),
        )


@pytest.fixture
def project(tmp_path, monkeypatch) -> Path:
    """A project folder: a copy of settings.toml, a .env.example, a test set of four questions and their files."""
    shutil.copy(REPOSITORY_ROOT / "settings.toml", tmp_path / "settings.toml")
    (tmp_path / ".env.example").write_text(f"{SECRET_NAME}=\n")
    write_questions(tmp_path, QUESTIONS)
    for source in ("handbook/severance.md", "handbook/moonlighting.md", "manager_playbook/promotion.md"):
        path = tmp_path / "data" / source
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("# A document\n")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv(SECRET_NAME, SECRET_VALUE)
    return tmp_path


def write_questions(project_folder: Path, questions: list[object]) -> None:
    path = project_folder / "evals" / "eval_questions.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join((item if isinstance(item, str) else json.dumps(item)) + "\n" for item in questions))


def run_main(monkeypatch, capsys, *arguments: str) -> tuple[int, str, str]:
    """Run the eval with the given arguments; return the exit code, standard output and standard error."""
    monkeypatch.setattr(sys, "argv", ["eval", *arguments])
    code = eval_main.main()
    captured = capsys.readouterr()
    assert SECRET_VALUE not in captured.out + captured.err
    return code, captured.out, captured.err


def results_files(project_folder: Path) -> list[Path]:
    return sorted((project_folder / "evals" / "results").glob("*.json"))


# --- The errors, each before any strategy or judge is created --------------------------------


def test_main_fails_without_a_settings_file(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    code, _, err = run_main(monkeypatch, capsys)
    assert code == 1
    assert err.startswith("settings: settings.toml was not found")


def test_main_refuses_an_invalid_parameter_before_any_strategy(project, monkeypatch, capsys):
    stubbed = StubbedEval(monkeypatch)
    code, _, err = run_main(monkeypatch, capsys, "--top-k", "0")
    assert code == 1
    assert err.startswith("parameters: ")
    assert "top_k" in err
    assert stubbed.log == []


def test_main_refuses_runs_below_one(project, monkeypatch, capsys):
    StubbedEval(monkeypatch)
    code, _, err = run_main(monkeypatch, capsys, "--runs", "0")
    assert (code, err.startswith("parameters: ")) == (1, True)


def test_main_fails_without_the_secret_and_shows_only_its_name(project, monkeypatch, capsys):
    stubbed = StubbedEval(monkeypatch)
    monkeypatch.delenv(SECRET_NAME)
    code, _, err = run_main(monkeypatch, capsys)
    assert code == 1
    assert err.startswith("secrets: ")
    assert SECRET_NAME in err
    assert stubbed.log == []


def test_main_reports_every_problem_of_the_test_set_before_weaviate(project, monkeypatch, capsys):
    stubbed = StubbedEval(monkeypatch)
    write_questions(project, ["{not json", {**QUESTIONS[0], "access_level": "guest"}])
    code, _, err = run_main(monkeypatch, capsys)
    assert code == 1
    lines = err.splitlines()
    assert lines[0] == f"test set: {project / 'evals' / 'eval_questions.jsonl'}"
    assert lines[1:] == ["line 1: not a JSON object", "line 2 (SEV): access level 'guest' is not one of employee, manager"]
    assert stubbed.collection_names == []


@pytest.mark.parametrize(
    ("arguments", "state", "hint"),
    [
        ((), collection_state(CollectionStateKind.MISSING), "Run: make migrate"),
        (
            ("--weaviate-collection", "TestOtherChunk"),
            collection_state(CollectionStateKind.MISSING, "TestOtherChunk"),
            "Run: uv run migrate chunks --weaviate-collection TestOtherChunk",
        ),
        (
            ("--weaviate-collection", "TestOtherChunk"),
            collection_state(CollectionStateKind.DIFFERING, "TestOtherChunk"),
            "uv run migrate chunks --recreate --weaviate-collection TestOtherChunk",
        ),
    ],
    ids=["missing-production", "missing-other", "differing-other"],
)
def test_main_stops_on_a_collection_that_is_not_matching(project, monkeypatch, capsys, arguments, state, hint):
    stubbed = StubbedEval(monkeypatch, database=StubChunkDatabase(state))
    code, _, err = run_main(monkeypatch, capsys, *arguments)
    assert code == 1
    assert err.startswith(state.message)
    assert hint in err
    assert stubbed.log == []


def test_main_stops_on_an_empty_collection(project, monkeypatch, capsys):
    stubbed = StubbedEval(monkeypatch, database=StubChunkDatabase(chunks=()))
    code, _, err = run_main(monkeypatch, capsys)
    assert code == 1
    assert err == "collection NovaOpsChunk holds no chunk\nRun: uv run ingest chunks --weaviate-collection NovaOpsChunk\n"
    assert stubbed.log == []


@pytest.mark.parametrize(
    ("subject_database", "text"),
    [
        (StubSubjectDatabase(SUBJECTS_MISSING), f"{SUBJECTS_MISSING.message}\nRun: uv run migrate subjects"),
        (
            StubSubjectDatabase(SUBJECTS_DIFFERING),
            f"{SUBJECTS_DIFFERING.message}\n{differing_collection_note(CollectionKind.SUBJECTS, 'NovaOpsSubject')}",
        ),
        (
            StubSubjectDatabase(found_subjects=()),
            "subject collection NovaOpsSubject holds no subjects; query takes the subjects of each search query from it"
            "\nRun: uv run ingest subjects --weaviate-collection NovaOpsSubject",
        ),
    ],
    ids=["missing", "differing", "empty"],
)
def test_main_stops_on_a_subject_collection_that_cannot_be_planned_from(
    project, monkeypatch, capsys, subject_database, text
):
    stubbed = StubbedEval(monkeypatch, subject_database=subject_database)
    code, out, err = run_main(monkeypatch, capsys)
    assert code == 1
    assert (out, err) == ("", f"{text}\n")
    assert stubbed.log == []
    assert results_files(project) == []


def test_main_checks_the_subject_collection_after_the_measured_collection(project, monkeypatch, capsys):
    StubbedEval(
        monkeypatch,
        database=StubChunkDatabase(collection_state(CollectionStateKind.MISSING)),
        subject_database=StubSubjectDatabase(SUBJECTS_MISSING),
    )
    code, _, err = run_main(monkeypatch, capsys)
    assert code == 1
    assert err == "collection NovaOpsChunk is missing\nRun: make migrate\n"


def test_main_reports_weaviate_not_answering(project, monkeypatch, capsys):
    StubbedEval(monkeypatch, database=UnavailableChunkDatabase())
    code, _, err = run_main(monkeypatch, capsys)
    assert code == 1
    assert "Weaviate does not answer over REST at 127.0.0.1:8080" in err
    assert "Run: make weaviate-up" in err


# --- The parameters ------------------------------------------------------------------------


def test_main_passes_each_parameter_to_the_settings(project, monkeypatch, capsys):
    stubbed = StubbedEval(monkeypatch)
    write_questions(project / "other", QUESTIONS[:1])
    stubbed.database.state = collection_state(CollectionStateKind.MATCHING, "TestOtherChunk")
    code, _, _ = run_main(
        monkeypatch,
        capsys,
        "--top-k", "5",
        "--retrieve-n", "20",
        "--search", "hybrid",
        "--rewriting-max-queries", "2",
        "--planner-max-subjects", "1",
        "--planner-min-subjects", "1",
        "--no-rewriting",
        "--runs", "1",
        "--questions", "other/evals/eval_questions.jsonl",
        "--results", "out",
        "--weaviate-collection", "TestOtherChunk",
    )  # fmt: skip
    assert code == 0
    [settings] = stubbed.settings
    defaults = settings.query.defaults
    assert (defaults.top_k, defaults.retrieve_n, defaults.search) == (5, 20, "hybrid")
    assert (defaults.rewriting_max_queries, defaults.planner_max_subjects, defaults.rewriting) == (2, 1, False)
    assert defaults.planner_min_subjects == 1
    assert settings.evals.defaults.runs == 1
    assert settings.evals.defaults.questions == project / "other" / "evals" / "eval_questions.jsonl"
    assert stubbed.collection_names == ["TestOtherChunk"]
    assert len(list((project / "out").glob("*.json"))) == 1


def test_main_passes_the_planner_sector_to_the_settings(project, monkeypatch, capsys):
    stubbed = StubbedEval(monkeypatch)
    code, _, _ = run_main(monkeypatch, capsys, "--runs", "1", "--planner-sector", "0.06")
    assert code == 0
    assert stubbed.settings[0].query.defaults.planner_sector == 0.06
    record = read_results_file(results_files(project)[0])
    assert record.configuration["parameters"]["planner_sector"] == 0.06
    assert record.configuration["query_steps"]["planning"]["model"] == "vector: NovaOpsSubject, sector 0.06"


def test_main_refuses_a_planner_sector_that_is_not_a_number_with_the_usage(project, monkeypatch, capsys):
    stubbed = StubbedEval(monkeypatch)
    monkeypatch.setattr(sys, "argv", ["eval", "--planner-sector", "abc"])
    with pytest.raises(SystemExit) as stopped:
        eval_main.main()
    assert stopped.value.code == 2
    assert "usage: eval" in capsys.readouterr().err
    assert stubbed.log == []


def test_main_refuses_a_negative_planner_sector_before_any_strategy(project, monkeypatch, capsys):
    stubbed = StubbedEval(monkeypatch)
    code, _, err = run_main(monkeypatch, capsys, "--planner-sector", "-1")
    assert code == 1
    assert err.startswith("parameters: ")
    assert "planner_sector" in err
    assert (stubbed.log, stubbed.collection_names) == ([], [])


def test_main_passes_the_planner_minimum_to_the_settings(project, monkeypatch, capsys):
    stubbed = StubbedEval(monkeypatch)
    code, _, _ = run_main(monkeypatch, capsys, "--runs", "1", "--planner-min-subjects", "3")
    assert code == 0
    assert stubbed.settings[0].query.defaults.planner_min_subjects == 3
    record = read_results_file(results_files(project)[0])
    assert record.configuration["parameters"]["planner_min_subjects"] == 3


def test_main_refuses_a_planner_minimum_that_is_not_a_whole_number_with_the_usage(project, monkeypatch, capsys):
    stubbed = StubbedEval(monkeypatch)
    monkeypatch.setattr(sys, "argv", ["eval", "--planner-min-subjects", "1.5"])
    with pytest.raises(SystemExit) as stopped:
        eval_main.main()
    assert stopped.value.code == 2
    assert "usage: eval" in capsys.readouterr().err
    assert stubbed.log == []


@pytest.mark.parametrize(
    "arguments",
    [("--planner-max-subjects", "1"), ("--planner-min-subjects", "0")],
    ids=["maximum-below-the-default-minimum", "minimum-of-zero"],
)
def test_main_refuses_a_planner_minimum_out_of_range_before_any_strategy(project, monkeypatch, capsys, arguments):
    stubbed = StubbedEval(monkeypatch)
    code, _, err = run_main(monkeypatch, capsys, *arguments)
    assert code == 1
    assert err.startswith("parameters: ")
    assert "planner_min_subjects" in err
    assert (stubbed.log, stubbed.collection_names) == ([], [])


@pytest.mark.parametrize(("arguments", "rewriting", "planner"), [(("--rewriting",), True, "all"), ((), False, "all")])
def test_main_passes_rewriting_and_the_planner_breadth(project, monkeypatch, capsys, arguments, rewriting, planner):
    stubbed = StubbedEval(monkeypatch)
    code, _, _ = run_main(monkeypatch, capsys, "--runs", "1", "--planner-max-subjects", "all", *arguments)
    assert code == 0
    defaults = stubbed.settings[0].query.defaults
    assert (defaults.rewriting, defaults.planner_max_subjects) == (rewriting, planner)


# --- The whole eval ------------------------------------------------------------------------


def test_main_runs_the_test_set_each_run_and_saves_a_file_per_run(project, monkeypatch, capsys):
    stubbed = StubbedEval(monkeypatch)
    code, out, err = run_main(monkeypatch, capsys, "--runs", "2")
    assert (code, err) == (0, "")
    files = results_files(project)
    assert len(files) == 2
    assert "Run:                     1 of 2" in out
    assert "Run:                     2 of 2" in out
    assert stubbed.log == ["create_query_strategies", "create_answer_judges"]
    record = read_results_file(files[0])
    assert [question.question_id for question in record.question_records] == ["SEV", "MOON", "AWS", "PROMO_MANAGER"]
    sev, moon, aws, promo = record.question_records
    assert (sev.kept_recall, sev.drop_out_points, sev.judge_scores["faithfulness"]) == (1, ("cited",), 1.0)
    assert moon.kept_recall == 1
    assert (aws.refused, aws.kept_recall) == (True, None)
    assert promo.kept_recall == 1
    assert record.configuration["judges"]["faithfulness"] == {"model": "gpt-6.1-terra", "reasoning_effort": "medium"}
    assert record.configuration["collection"] == {"name": "NovaOpsChunk", "chunk_count": 3}
    assert record.configuration["query_steps"]["planning"] == {
        "model": "vector: NovaOpsSubject, sector 0.04",
        "reasoning_effort": None,
    }
    # Every question of both runs got its pipeline with the one checked subject collection, and was planned by it.
    assert stubbed.checked_subject_collections == [CheckedSubjectCollection(stubbed.subject_database, 2)] * 8
    assert stubbed.subject_database.log == ["search_by_vector"] * 8
    data = json.loads(files[0].read_text())
    assert data["questions"][0]["search_queries"][0]["similarities"] == {SUBJECT: 0.52, "pay_and_benefits": 0.30}


def test_main_records_a_failed_question_and_runs_the_next(project, monkeypatch, capsys):
    StubbedEval(monkeypatch, answering=MoonlightingFailingAnsweringStrategy())
    code, out, _ = run_main(monkeypatch, capsys, "--runs", "1")
    assert code == 0
    data = json.loads(results_files(project)[0].read_text())
    sev, moon, aws, _ = data["questions"]
    assert moon["failure"]["reason"] == "OpenAI: the connection to OpenAI was lost"
    assert "processor 'answering'" in moon["failure"]["step"]
    assert sev["failure"] is None
    assert aws["refusal"]["refused"] is True
    assert "Failed:                  1" in out


def test_main_stops_when_weaviate_is_lost_and_keeps_the_files_of_finished_runs(project, monkeypatch, capsys):
    StubbedEval(monkeypatch, database=LostChunkDatabase(lost_at_search=5))
    code, out, err = run_main(monkeypatch, capsys, "--runs", "2")
    assert code == 1
    assert len(results_files(project)) == 1
    assert "Run:                     1 of 2" in out
    assert "Weaviate does not answer over gRPC at 127.0.0.1:50051" in err
    assert "Run: make weaviate-up" in err


def test_main_returns_one_after_writing_the_files_when_a_run_found_a_leak(project, monkeypatch, capsys):
    StubbedEval(monkeypatch, database=StubChunkDatabase(apply_groups=False))
    code, out, err = run_main(monkeypatch, capsys, "--runs", "1")
    assert code == 1
    assert len(results_files(project)) == 1
    assert "leaks found: " in err
    assert "Leaks:                   " in out
