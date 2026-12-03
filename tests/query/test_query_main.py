"""Tests of the command query, with stubs in place of ChunkDatabase, the OpenAI client and the model strategies."""

import shutil
import sys
from dataclasses import replace
from datetime import date
from pathlib import Path

import anyio
import openai
import pytest

import rag_advanced.query.main as query_main
from rag_advanced.db.collection_definition import (
    Audience,
    CollectionKind,
    CollectionState,
    CollectionStateKind,
    FoundChunk,
)
from rag_advanced.db.collection_hints import differing_collection_note
from rag_advanced.db.weaviate_database import DatabaseUnavailableError
from rag_advanced.doctor.main import RUN_WEAVIATE_UP
from rag_advanced.query.main import QueryStrategies, create_query_pipeline, format_report
from rag_advanced.query.query_pipeline.collector.cited_answer_collector_handler import CitedAnswerCollectorHandler
from rag_advanced.query.query_pipeline.feeder.question_feeder_handler import QuestionFeederHandler
from rag_advanced.query.query_pipeline.processors.answering.strategy.answering_strategy import AnsweringStrategy
from rag_advanced.query.query_pipeline.processors.planning.strategy.subject_planning_strategy import (
    SubjectPlanningStrategy,
)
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
from rag_advanced.query.query_pipeline.shared.messages.cited_answer_message import CitedAnswerMessage, Citations
from rag_advanced.query.query_pipeline.shared.messages.planned_question_message import PlannedSearchQuery
from rag_advanced.query.query_pipeline.shared.messages.question_message import RewritingReport
from rag_advanced.query.query_pipeline.shared.messages.reranked_chunks_message import RerankingReport
from rag_advanced.query.query_pipeline.shared.messages.retrieved_chunks_message import (
    RetrievedSearchQuery,
    SubjectFilterRetry,
)
from rag_advanced.query.query_pipeline.shared.query_request import check_query_request, create_question_message
from rag_advanced.settings import apply_parameters, load_settings

REPOSITORY_ROOT = Path(__file__).parents[2]
COLLECTION_NAME = "NovaOpsChunk"
SECRET_NAME = "OPENAI_API_KEY"
SECRET_VALUE = "test-value-of-the-secret"
MATCHING = CollectionState(COLLECTION_NAME, CollectionStateKind.MATCHING, ())
MISSING = CollectionState(COLLECTION_NAME, CollectionStateKind.MISSING, ())
DIFFERING = CollectionState(COLLECTION_NAME, CollectionStateKind.DIFFERING, ("property 'subjects' is missing",))
EMPLOYEE_REQUEST = '{"question": "How do promotions work?", "access_level": "employee", "id": "L6_PROMO"}'


def chunk(chunk_id: str, source: str, text: str, last_updated: date, subjects: tuple[str, ...]) -> FoundChunk:
    corpus = source.split("/")[0]
    audience = Audience.MANAGER if corpus == "manager_playbook" else Audience.ALL
    return FoundChunk(
        chunk_id=chunk_id,
        rank=0,
        text=text,
        source=source,
        corpus=corpus,
        audience=audience,
        last_updated=last_updated,
        subjects=subjects,
    )


PROMOTION = chunk(
    "uuid-promotion",
    "manager_playbook/promotion.md",
    "The manager owns the promotion case.",
    date(2024, 8, 5),
    ("careers_titles_and_promotions",),
)
CAREER = chunk(
    "uuid-career",
    "handbook/making-a-career.md",
    "Promotion cycles run twice per year.",
    date(2024, 2, 21),
    ("careers_titles_and_promotions",),
)
QA = chunk(
    "uuid-qa",
    "handbook/titles-for-QA.md",
    "A QA engineer moves from O3 to O4 with evidence.",
    date(2025, 4, 13),
    ("careers_titles_and_promotions",),
)
ALL_CHUNKS = (PROMOTION, CAREER, QA)


class StubChunkDatabase:
    """Holds chunks of both groups and applies the filter of a search as Weaviate would; records calls in `log`."""

    def __init__(self, state: CollectionState = MATCHING, chunks: tuple[FoundChunk, ...] = ALL_CHUNKS) -> None:
        self.state = state
        self.chunks = chunks
        self.log: list = []

    def __enter__(self):
        self.log.append("open")
        return self

    def __exit__(self, *exc_info):
        return None

    def check_collection(self) -> CollectionState:
        return self.state

    def count_chunks(self) -> int:
        return len(self.chunks)

    def search_by_vector(self, vector, chunk_filter, limit):
        self.log.append(("search_by_vector", chunk_filter, limit))
        return self._found(chunk_filter, limit)

    def search_by_keywords(self, text, chunk_filter, limit):
        self.log.append(("search_by_keywords", chunk_filter, limit))
        return self._found(chunk_filter, limit)

    def _found(self, chunk_filter, limit):
        recency_range = chunk_filter.recency_range
        found = [
            item
            for item in self.chunks
            if item.audience in chunk_filter.groups
            and (not chunk_filter.subjects or set(item.subjects) & set(chunk_filter.subjects))
            and (recency_range is None or recency_range.date_from is None or item.last_updated >= recency_range.date_from)
            and (recency_range is None or recency_range.date_to is None or item.last_updated <= recency_range.date_to)
        ]
        return [replace(item, rank=rank) for rank, item in enumerate(found[:limit], start=1)]


class UnavailableChunkDatabase:
    """Stands in for ChunkDatabase when Weaviate does not answer over REST."""

    def __enter__(self):
        raise DatabaseUnavailableError("REST", "127.0.0.1", 8080, "connection refused")

    def __exit__(self, *exc_info):
        return None


class LostChunkDatabase(StubChunkDatabase):
    """Loses Weaviate during a search."""

    def search_by_vector(self, vector, chunk_filter, limit):
        raise DatabaseUnavailableError("gRPC", "127.0.0.1", 50051, "connection lost")


class StubOpenAIClient:
    """Stands in for the OpenAI client; the stub strategies never use it."""

    def __enter__(self):
        return self

    def __exit__(self, *exc_info):
        return None


class StubQueryRewritingStrategy(QueryRewritingStrategy):
    def __init__(self, answer: tuple[str, ...] = ()) -> None:
        self.answer = answer
        self.requests: list[tuple[str, int]] = []

    def rewrite(self, question, max_queries):
        self.requests.append((question, max_queries))
        return self.answer


class StubSubjectPlanningStrategy(SubjectPlanningStrategy):
    def __init__(self) -> None:
        self.requests: list[str] = []

    def plan(self, search_query, max_subjects):
        self.requests.append(search_query)
        return ("careers_titles_and_promotions",)


class StubQueryEmbeddingStrategy(QueryEmbeddingStrategy):
    def __init__(self) -> None:
        self.texts: list[str] = []

    def embed(self, text):
        self.texts.append(text)
        return (1.0, 0.0)


class StubRerankingStrategy(RerankingStrategy):
    """Keeps the first top_k candidates in their order and records each request's top_k."""

    def __init__(self) -> None:
        self.requests: list[int] = []

    def rerank(self, question, candidates, top_k):
        self.requests.append(top_k)
        return tuple(item.chunk_id for item in candidates[:top_k])


class StubAnsweringStrategy(AnsweringStrategy):
    """Cites the first kept chunk and records the kept chunks of each request."""

    def __init__(self) -> None:
        self.requests: list[tuple[FoundChunk, ...]] = []

    def answer(self, question, kept_chunks):
        self.requests.append(tuple(kept_chunks))
        if not kept_chunks:
            return "The documents do not answer the question."
        return f"Promotion cycles run twice per year [{kept_chunks[0].source}]."


class FailingAnsweringStrategy(AnsweringStrategy):
    def answer(self, question, kept_chunks):
        raise openai.OpenAIError("the connection to OpenAI was lost")


class StubStrategies:
    """The stub strategies of a run; the retrieval is the real vector strategy over the given database."""

    def __init__(self, rewriting_answer: tuple[str, ...] = (), answering: AnsweringStrategy | None = None) -> None:
        self.query_rewriting = StubQueryRewritingStrategy(rewriting_answer)
        self.subject_planning = StubSubjectPlanningStrategy()
        self.query_embedding = StubQueryEmbeddingStrategy()
        self.reranking = StubRerankingStrategy()
        self.answering = answering or StubAnsweringStrategy()
        self.log: list[str] = []

    def create(self, settings, openai_client, chunk_database) -> QueryStrategies:
        self.log.append("create_query_strategies")
        return QueryStrategies(
            query_rewriting=self.query_rewriting,
            subject_planning=self.subject_planning,
            query_embedding=self.query_embedding,
            retrieval=VectorRetrievalStrategy(chunk_database),
            reranking=self.reranking,
            answering=self.answering,
        )


@pytest.fixture
def project(tmp_path, monkeypatch) -> Path:
    """A project folder with a copy of settings.toml, a .env.example naming the secret, and the secret set."""
    shutil.copy(REPOSITORY_ROOT / "settings.toml", tmp_path / "settings.toml")
    (tmp_path / ".env.example").write_text(f"{SECRET_NAME}=\n")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv(SECRET_NAME, SECRET_VALUE)
    return tmp_path


def run_main(monkeypatch, capsys, request: str, database=None, strategies: StubStrategies | None = None):
    """Run main with the given request; return the exit code, standard output, standard error and the stubs."""
    database = database if database is not None else StubChunkDatabase()
    strategies = strategies or StubStrategies()
    monkeypatch.setattr(query_main, "ChunkDatabase", lambda weaviate_settings: database)
    monkeypatch.setattr(query_main, "OpenAIClient", StubOpenAIClient)
    monkeypatch.setattr(query_main, "create_query_strategies", strategies.create)
    monkeypatch.setattr(sys, "argv", ["query", request])
    code = query_main.main()
    captured = capsys.readouterr()
    assert SECRET_VALUE not in captured.out + captured.err
    return code, captured.out, captured.err, database, strategies


# --- main ------------------------------------------------------------------------


def test_main_prints_the_report_of_an_employee_and_returns_0(project, monkeypatch, capsys):
    code, out, err, database, strategies = run_main(monkeypatch, capsys, EMPLOYEE_REQUEST)
    assert (code, err) == (0, "")
    assert out.startswith("Question:      How do promotions work?\nAccess level:  employee (groups: all)\n")
    assert "Period:        none" in out
    assert "manager_playbook/" not in out
    assert "[handbook/making-a-career.md]" in out


def test_main_passes_a_given_top_k_to_the_reranking(project, monkeypatch, capsys):
    request = '{"question": "How do promotions work?", "access_level": "manager", "parameters": {"top_k": 2}}'
    code, _, _, _, strategies = run_main(monkeypatch, capsys, request)
    assert code == 0
    assert strategies.reranking.requests == [2]


def test_main_adds_the_rewriting_when_it_is_on(project, monkeypatch, capsys):
    request = '{"question": "How do promotions work?", "access_level": "employee", "parameters": {"rewriting": true}}'
    strategies = StubStrategies(rewriting_answer=("promotion cycles", "QA levels"))
    code, out, _, _, _ = run_main(monkeypatch, capsys, request, strategies=strategies)
    assert code == 0
    assert strategies.query_rewriting.requests == [("How do promotions work?", 5)]
    assert "Search query 2: QA levels" in out


@pytest.mark.parametrize(
    ("request_text", "line"),
    [
        ("not json", "access denied: the request is not a JSON object"),
        ('{"question": "x", "access_level": "guest"}', "access denied: access level 'guest' is not one of employee, manager"),
        (
            '{"question": "x", "access_level": "employee", "parameters": {"access_employee": ["all", "manager"]}}',
            "invalid request: 'access_employee' is not a run parameter",
        ),
        ('{"question": "x", "access_level": "employee", "parameters": {"top_k": 0}}', "parameters: "),
    ],
    ids=["not-json", "unknown-access-level", "parameter-of-access", "invalid-value"],
)
def test_main_refuses_a_request_before_weaviate_and_any_strategy(project, monkeypatch, capsys, request_text, line):
    code, out, err, database, strategies = run_main(monkeypatch, capsys, request_text)
    assert code == 1
    assert out == ""
    assert err.startswith(line)
    assert database.log == []
    assert strategies.log == []


def test_main_reports_settings_that_do_not_load(project, monkeypatch, capsys):
    def missing(*arguments):
        raise FileNotFoundError("settings.toml was not found in /nowhere or any folder above it")

    monkeypatch.setattr(query_main, "load_settings", missing)
    code, _, err, database, strategies = run_main(monkeypatch, capsys, EMPLOYEE_REQUEST)
    assert code == 1
    assert err.startswith("settings: settings.toml was not found")
    assert (database.log, strategies.log) == ([], [])


def test_main_reports_a_group_of_access_that_is_not_an_audience(project, monkeypatch, capsys):
    settings_file = project / "settings.toml"
    text = settings_file.read_text()
    settings_file.write_text(text.replace('manager = ["all", "manager"]', 'manager = ["all", "managers"]'))
    code, _, err, database, _ = run_main(monkeypatch, capsys, EMPLOYEE_REQUEST)
    assert code == 1
    assert err.startswith("settings: [access] manager: group 'managers' is not one of all, manager")
    assert database.log == []


def test_main_reports_a_missing_secret_by_its_name_only(project, monkeypatch, capsys):
    monkeypatch.delenv(SECRET_NAME)
    code, _, err, database, _ = run_main(monkeypatch, capsys, EMPLOYEE_REQUEST)
    assert code == 1
    assert err.startswith("secrets: Missing secrets: OPENAI_API_KEY.")
    assert "Copy .env.example to .env and fill it in." in err
    assert database.log == []


@pytest.mark.parametrize(
    ("state", "hint"),
    [(MISSING, "Run: make migrate"), (DIFFERING, differing_collection_note(CollectionKind.CHUNKS, "NovaOpsChunk"))],
    ids=["missing", "differing"],
)
def test_main_stops_on_a_collection_that_is_not_matching(project, monkeypatch, capsys, state, hint):
    code, _, err, _, strategies = run_main(monkeypatch, capsys, EMPLOYEE_REQUEST, database=StubChunkDatabase(state))
    assert code == 1
    assert err == f"{state.message}\n{hint}\n"
    assert strategies.log == []


def test_main_stops_on_an_empty_collection(project, monkeypatch, capsys):
    code, _, err, _, strategies = run_main(monkeypatch, capsys, EMPLOYEE_REQUEST, database=StubChunkDatabase(chunks=()))
    assert code == 1
    assert err == "collection NovaOpsChunk holds no chunk\nRun: uv run ingest chunks --weaviate-collection NovaOpsChunk\n"
    assert strategies.log == []


def test_main_reports_weaviate_not_answering(project, monkeypatch, capsys):
    code, _, err, _, _ = run_main(monkeypatch, capsys, EMPLOYEE_REQUEST, database=UnavailableChunkDatabase())
    assert code == 1
    assert err == f"Weaviate does not answer over REST at 127.0.0.1:8080: connection refused\n{RUN_WEAVIATE_UP}\n"


def test_main_reports_weaviate_lost_during_a_search(project, monkeypatch, capsys):
    code, _, err, _, _ = run_main(monkeypatch, capsys, EMPLOYEE_REQUEST, database=LostChunkDatabase())
    assert code == 1
    assert err == f"Weaviate does not answer over gRPC at 127.0.0.1:50051: connection lost\n{RUN_WEAVIATE_UP}\n"


def test_main_reports_a_failed_model_call(project, monkeypatch, capsys):
    strategies = StubStrategies(answering=FailingAnsweringStrategy())
    code, out, err, _, _ = run_main(monkeypatch, capsys, EMPLOYEE_REQUEST, strategies=strategies)
    assert code == 1
    assert out == ""
    assert err == "OpenAI: the connection to OpenAI was lost\n"


# --- create_query_pipeline ----------------------------------------------------------


def run_pipeline(request: dict, parameters: dict, strategies: StubStrategies, database: StubChunkDatabase):
    settings = apply_parameters(load_settings(REPOSITORY_ROOT), "query", parameters)
    message = create_question_message(check_query_request(request, settings.access), settings)
    query_strategies = strategies.create(settings, StubOpenAIClient(), database)
    pipeline = create_query_pipeline(
        settings, QuestionFeederHandler((message,)), CitedAnswerCollectorHandler(), query_strategies
    )
    return anyio.run(pipeline.run)


def test_create_query_pipeline_lets_no_manager_chunk_reach_the_answer_of_an_employee():
    strategies, database = StubStrategies(), StubChunkDatabase()
    request = {"question": "How do promotions work?", "access_level": "employee"}
    [cited_answer] = run_pipeline(request, {}, strategies, database)
    [kept_chunks] = strategies.answering.requests
    assert kept_chunks
    assert {item.audience for item in kept_chunks} == {Audience.ALL}
    assert {item.audience for item in cited_answer.reranking.kept} == {Audience.ALL}
    assert all(entry[1].groups == (Audience.ALL,) for entry in database.log if entry != "open")


def test_create_query_pipeline_gives_a_manager_both_groups():
    strategies, database = StubStrategies(), StubChunkDatabase()
    request = {"question": "How do I get one of my reports promoted?", "access_level": "manager"}
    [cited_answer] = run_pipeline(request, {}, strategies, database)
    assert {item.source for item in cited_answer.search_queries[0].candidates} == {item.source for item in ALL_CHUNKS}


def test_create_query_pipeline_without_rewriting_makes_no_rewriting_call():
    strategies = StubStrategies(rewriting_answer=("never",))
    [cited_answer] = run_pipeline(
        {"question": "How do promotions work?", "access_level": "employee"}, {}, strategies, StubChunkDatabase()
    )
    assert strategies.query_rewriting.requests == []
    assert cited_answer.rewriting is None
    assert strategies.subject_planning.requests == ["How do promotions work?"]


def test_create_query_pipeline_with_rewriting_plans_embeds_and_retrieves_each_search_query():
    strategies, database = StubStrategies(rewriting_answer=("promotion cycles", "QA levels")), StubChunkDatabase()
    request = {"question": "How do promotions work?", "access_level": "employee"}
    [cited_answer] = run_pipeline(request, {"rewriting": True}, strategies, database)
    assert strategies.subject_planning.requests == ["promotion cycles", "QA levels"]
    assert strategies.query_embedding.texts == ["promotion cycles", "QA levels"]
    assert len([entry for entry in database.log if entry != "open"]) == 2
    assert [item.search_query.text for item in cited_answer.search_queries] == ["promotion cycles", "QA levels"]


# --- format_report -------------------------------------------------------------------

TITLES_QA = chunk(
    "uuid-qa",
    "handbook/titles-for-QA.md",
    "A QA engineer moves from O3 to O4 when ...",
    date(2025, 4, 13),
    ("careers_titles_and_promotions",),
)
TITLES_PROGRAMMERS = chunk(
    "uuid-programmers",
    "handbook/titles-for-programmers.md",
    "A programmer moves to the next level when ...",
    date(2025, 4, 28),
    ("careers_titles_and_promotions",),
)
TITLES_DESIGNERS = chunk(
    "uuid-designers",
    "handbook/titles-for-designers.md",
    "A designer moves to the next level when ...",
    date(2025, 6, 5),
    ("careers_titles_and_promotions",),
)
EXAMPLE_ANSWER = (
    "For QA, the move from O3 to O4 asks for ... [handbook/titles-for-QA.md]. For programmers, "
    "the next level asks for ... [handbook/titles-for-programmers.md]."
)


def ranked(*chunks: FoundChunk) -> tuple[FoundChunk, ...]:
    return tuple(replace(item, rank=rank) for rank, item in enumerate(chunks, start=1))


def cited_answer(
    updated=None,
    search_queries=None,
    kept=ranked(TITLES_QA, TITLES_PROGRAMMERS, TITLES_DESIGNERS),
    candidate_count=3,
    answer=EXAMPLE_ANSWER,
    citations=Citations(("handbook/titles-for-QA.md", "handbook/titles-for-programmers.md"), ()),
    rewriting=None,
    reranking_repairs=(),
) -> CitedAnswerMessage:
    settings = load_settings(REPOSITORY_ROOT)
    request = {"question": "How do I get promoted?", "access_level": "employee"}
    if updated is not None:
        request["updated"] = updated
    metadata = create_question_message(check_query_request(request, settings.access), settings).metadata
    if search_queries is None:
        search_queries = (
            RetrievedSearchQuery(
                search_query=PlannedSearchQuery("How do I get promoted?", ("devices_security_and_systems",), None),
                candidates=ranked(TITLES_QA, TITLES_PROGRAMMERS, TITLES_DESIGNERS),
                subject_filter_retry=SubjectFilterRetry(("devices_security_and_systems",), 3),
            ),
        )
    return CitedAnswerMessage(
        metadata=metadata,
        rewriting=rewriting,
        search_queries=search_queries,
        reranking=RerankingReport(candidate_count=candidate_count, kept=kept, repairs=reranking_repairs),
        answer=answer,
        citations=citations,
    )


def test_format_report_returns_the_report_of_the_design_example():
    report = format_report(cited_answer(updated={"from": "2025-01-01", "to": "2026-06-30"}))
    assert report == (
        "Question:      How do I get promoted?\n"
        "Access level:  employee (groups: all)\n"
        "Period:        from 2025-01-01 to 2026-06-30\n"
        "\n"
        "Answer:\n"
        "  For QA, the move from O3 to O4 asks for ... [handbook/titles-for-QA.md]. For\n"
        "  programmers, the next level asks for ... [handbook/titles-for-programmers.md].\n"
        "\n"
        "Sources:\n"
        "  1. handbook/titles-for-QA.md            updated 2025-04-13\n"
        '     "A QA engineer moves from O3 to O4 when ..."\n'
        "  2. handbook/titles-for-programmers.md   updated 2025-04-28\n"
        '     "A programmer moves to the next level when ..."\n'
        "  Unknown citations: none\n"
        "\n"
        "How it was found:\n"
        "  Search query 1: How do I get promoted?\n"
        "    subjects:    devices_security_and_systems -> 0 candidates\n"
        "                 searched again without the subject filter -> 3 candidates\n"
        "    candidates:  1 handbook/titles-for-QA.md,\n"
        "                 2 handbook/titles-for-programmers.md,\n"
        "                 3 handbook/titles-for-designers.md (3)\n"
        "  Reranker:      kept 3 of 3\n"
        "                 1 handbook/titles-for-QA.md\n"
        "                 2 handbook/titles-for-programmers.md\n"
        "                 3 handbook/titles-for-designers.md\n"
        "  Repairs:       none"
    )
    assert max(len(line) for line in report.splitlines()) <= 80


@pytest.mark.parametrize(
    ("updated", "period"),
    [
        (None, "none"),
        ({"from": "2025-01-01"}, "from 2025-01-01"),
        ({"to": "2026-06-30"}, "to 2026-06-30"),
        ({"from": "2025-01-01", "to": "2026-06-30"}, "from 2025-01-01 to 2026-06-30"),
    ],
    ids=["none", "from", "to", "from-to"],
)
def test_format_report_shows_the_period(updated, period):
    assert f"\nPeriod:        {period}\n" in format_report(cited_answer(updated=updated))


def test_format_report_shows_the_planned_subjects_without_a_search_again():
    search_query = RetrievedSearchQuery(
        search_query=PlannedSearchQuery("How do I get promoted?", ("careers_titles_and_promotions",), None),
        candidates=ranked(TITLES_QA),
        subject_filter_retry=None,
    )
    report = format_report(cited_answer(search_queries=(search_query,)))
    assert "    subjects:    careers_titles_and_promotions\n    candidates:  1 handbook/titles-for-QA.md (1)\n" in report
    assert "searched again" not in report


def test_format_report_shows_why_a_search_query_has_no_subject_filter_and_no_candidate():
    search_query = RetrievedSearchQuery(
        search_query=PlannedSearchQuery("What was the AWS bill?", (), "the planner picked no subject"),
        candidates=(),
        subject_filter_retry=None,
    )
    report = format_report(
        cited_answer(
            search_queries=(search_query,),
            kept=(),
            candidate_count=0,
            answer="The documents do not answer the question.",
            citations=Citations((), ()),
        )
    )
    assert "    subjects:    none (the planner picked no subject)\n    candidates:  none (0)\n" in report
    assert "  Reranker:      kept 0 of 0\n  Repairs:       none" in report
    assert "Answer:\n  The documents do not answer the question.\n" in report
    assert "Sources:\n  none\n  Unknown citations: none\n" in report
    for section in ("Question:", "Access level:", "Period:", "Answer:", "Sources:", "How it was found:"):
        assert section in report


def test_format_report_lists_the_unknown_citations_apart():
    citations = Citations(("handbook/titles-for-QA.md",), ("handbook/severance.md", "1"))
    report = format_report(cited_answer(citations=citations))
    assert "  1. handbook/titles-for-QA.md   updated 2025-04-13\n" in report
    assert "  Unknown citations: handbook/severance.md, 1\n" in report


def test_format_report_lists_every_chunk_start_of_a_cited_source():
    second_qa = replace(TITLES_QA, chunk_id="uuid-qa-2", text="  QA titles\n  go from O1 to O6, " + "and on " * 12)
    report = format_report(
        cited_answer(kept=ranked(TITLES_QA, second_qa), citations=Citations(("handbook/titles-for-QA.md",), ()))
    )
    # Whitespace collapsed, cut at 70 characters, the cut's trailing space dropped.
    start = "QA titles go from O1 to O6, and on and on and on and on and on and on and on and"[:70].rstrip()
    assert '     "A QA engineer moves from O3 to O4 when ..."\n' f'     "{start}..."\n' in report


def test_format_report_lists_the_repairs_of_the_rewriting_then_of_the_reranking():
    rewriting = RewritingReport(
        returned=("a", "", "b"), kept=("a", "b"), repairs=("rewriting: dropped 1 empty search query",)
    )
    report = format_report(cited_answer(rewriting=rewriting, reranking_repairs=("reranking: dropped 1 repeated id",)))
    assert report.endswith(
        "  Repairs:       rewriting: dropped 1 empty search query\n"
        "                 reranking: dropped 1 repeated id"
    )


def test_format_report_wraps_the_candidates_at_80_characters():
    many = ranked(*(replace(TITLES_QA, chunk_id=f"uuid-{number}") for number in range(10)))
    search_query = RetrievedSearchQuery(
        search_query=PlannedSearchQuery("How do I get promoted?", ("careers_titles_and_promotions",), None),
        candidates=many,
        subject_filter_retry=None,
    )
    report = format_report(cited_answer(search_queries=(search_query,)))
    assert max(len(line) for line in report.splitlines()) <= 80
    assert "10 handbook/titles-for-QA.md (10)" in report
