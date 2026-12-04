"""Fixtures of the eval tests: final messages of query, created from a short description."""

from collections.abc import Sequence
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import pytest

from evals.judging.judge_results import JUDGE_NAMES, JudgeResult, RefusalResult
from evals.question_set import EvalQuestion
from evals.results_file import (
    QuestionFailure,
    QuestionResult,
    RunConfiguration,
    RunResult,
    create_run_configuration,
)
from evals.scoring.access_checking import Leak
from evals.scoring.retrieval_scoring import FileListScores, RankedFile, RetrievalScores
from evals.token_counting import ModelTokens
from rag_advanced.db.collection_definition import Audience, FoundChunk, FoundSubject
from rag_advanced.query.query_pipeline.shared.messages.cited_answer_message import CitedAnswerMessage, Citations
from rag_advanced.query.query_pipeline.shared.messages.planned_question_message import PlannedSearchQuery
from rag_advanced.query.query_pipeline.shared.messages.question_message import RewritingReport
from rag_advanced.query.query_pipeline.shared.messages.reranked_chunks_message import RerankingReport
from rag_advanced.query.query_pipeline.shared.messages.request_metadata import RequestMetadata, RunDescription
from rag_advanced.query.query_pipeline.shared.messages.retrieved_chunks_message import (
    RetrievedSearchQuery,
    SubjectFilterRetry,
)
from rag_advanced.settings import QueryDefaults, load_settings

REPOSITORY_ROOT = Path(__file__).parents[2]
GROUPS_OF_ACCESS_LEVEL = {"employee": (Audience.ALL,), "manager": (Audience.ALL, Audience.MANAGER)}


def found_chunk(source: str, rank: int, chunk_id: str) -> FoundChunk:
    """A chunk of `source`; its audience follows its corpus, as in data/."""
    corpus = source.split("/")[0]
    return FoundChunk(
        chunk_id=chunk_id,
        rank=rank,
        text=f"A passage of {source}.",
        source=source,
        corpus=corpus,
        audience=Audience.MANAGER if corpus == "manager_playbook" else Audience.ALL,
        last_updated=date(2024, 8, 5),
        subjects=("severance_and_termination",),
    )


def create_cited_answer_message(
    search_queries: Sequence[Sequence[str]] = (("handbook/severance.md",),),
    kept: Sequence[str] = ("handbook/severance.md",),
    cited: Sequence[str] = ("handbook/severance.md",),
    *,
    access_level: str = "employee",
    question: str = "How much severance do I get?",
    answer: str = "Severance is 4 weeks plus 2 weeks per year [handbook/severance.md].",
    retrieve_n: int = 10,
    top_k: int = 3,
    rewriting_repairs: Sequence[str] = (),
    reranking_repairs: Sequence[str] = (),
    retried_search_queries: Sequence[int] = (),
    unknown_citations: Sequence[str] = (),
) -> CitedAnswerMessage:
    """A final message: each search query with its candidates' sources in rank order, the kept sources, the cited ones.

    A search query whose index is in `retried_search_queries` records a search again without the subject filter.
    """
    parameters = QueryDefaults(
        search="vector",
        rewriting=bool(rewriting_repairs),
        rewriting_max_queries=5,
        planner_max_subjects="all",
        planner_sector=0.04,
        planner_min_subjects=2,
        retrieve_n=retrieve_n,
        top_k=top_k,
    )
    metadata = RequestMetadata(
        request_id="TEST",
        question=question,
        access_level=access_level,
        groups=GROUPS_OF_ACCESS_LEVEL[access_level],
        recency_range=None,
        run=RunDescription(parameters=parameters, models=(("answering", "gpt-6-luna"),)),
    )
    retrieved = tuple(
        RetrievedSearchQuery(
            search_query=PlannedSearchQuery(
                text=f"search query {index + 1}",
                subjects=(FoundSubject("severance_and_termination", 0.52),),
                no_subjects_reason=None,
            ),
            candidates=tuple(
                found_chunk(source, rank, f"q{index + 1}-c{rank}") for rank, source in enumerate(sources, start=1)
            ),
            subject_filter_retry=(
                SubjectFilterRetry(("devices_security_and_systems",), len(sources))
                if index in retried_search_queries
                else None
            ),
        )
        for index, sources in enumerate(search_queries)
    )
    rewriting = (
        RewritingReport(returned=("search query 1",), kept=("search query 1",), repairs=tuple(rewriting_repairs))
        if rewriting_repairs
        else None
    )
    candidate_count = len({chunk.chunk_id for query in retrieved for chunk in query.candidates})
    reranking = RerankingReport(
        candidate_count=candidate_count,
        kept=tuple(found_chunk(source, rank, f"k{rank}") for rank, source in enumerate(kept, start=1)),
        repairs=tuple(reranking_repairs),
    )
    return CitedAnswerMessage(
        metadata=metadata,
        rewriting=rewriting,
        search_queries=retrieved,
        reranking=reranking,
        answer=answer,
        citations=Citations(sources=tuple(cited), unknown=tuple(unknown_citations)),
    )


def create_question_result(
    question_id: str = "SEV_3YR",
    category: str = "single_fact",
    *,
    expect_refusal: bool = False,
    failed: bool = False,
    candidate_recall: int = 1,
    candidate_mrr: float = 1.0,
    kept_recall: int = 1,
    kept_mrr: float = 1.0,
    judge_scores: Sequence[float | None] = (1.0, 1.0, 1.0),
    refused: bool | None = True,
    cited_sources: Sequence[str] = (),
    repaired: bool = False,
    leak_count: int = 0,
    retried: bool = False,
    drop_out_point: str = "cited",
) -> QuestionResult:
    """The result of one question with the given scores; a refusal question gets the refusal check, no judges."""
    eval_question = EvalQuestion(
        line_number=1,
        question_id=question_id,
        access_level="employee",
        question="How much severance do I get?",
        expect_refusal=expect_refusal,
        key_facts=() if expect_refusal else ("The base is 4 weeks of pay",),
        expected_sources=() if expect_refusal else ("handbook/severance.md",),
        category=category,
        updated={"from": "2024-01-01"} if category == "recency" else None,
    )
    if failed:
        return QuestionResult(eval_question, QuestionFailure("step", "OpenAI: lost"), None, None, None, None, ())
    cited_answer = create_cited_answer_message(
        kept=() if expect_refusal else ("handbook/severance.md",),
        cited=cited_sources if expect_refusal else ("handbook/severance.md",),
        reranking_repairs=("reranking: dropped 1 repeated id",) if repaired else (),
        retried_search_queries=(0,) if retried else (),
    )
    leaks = tuple(Leak("manager_playbook/promotion.md", "manager", "candidate") for _ in range(leak_count))
    if expect_refusal:
        if refused is None:
            refusal_result = RefusalResult(None, None, "the model refused")
        else:
            refusal_result = RefusalResult(refused, "a sentence", None)
        return QuestionResult(eval_question, None, cited_answer, None, None, refusal_result, leaks)
    files = (RankedFile("handbook/severance.md", 1),)
    retrieval_scores = RetrievalScores(
        candidate_files=FileListScores(10, files, candidate_recall, candidate_mrr),
        kept_files=FileListScores(3, files, kept_recall, kept_mrr),
        drop_out_points=(("handbook/severance.md", drop_out_point),),
    )
    judge_results = {
        name: JudgeResult(score, None if score is not None else "the model refused", 1, ())
        for name, score in zip(JUDGE_NAMES, judge_scores, strict=True)
    }
    return QuestionResult(eval_question, None, cited_answer, retrieval_scores, judge_results, None, leaks)


def create_run_result(
    question_results: Sequence[QuestionResult],
    *,
    started: datetime = datetime(2026, 12, 2, 8, 15, 4, tzinfo=UTC),
    configuration: RunConfiguration | None = None,
    model_tokens: Sequence[ModelTokens] = (ModelTokens("gpt-6-luna", 4, 812_345, 905_112, 801_220),),
) -> RunResult:
    """A run of the given question results, with the configuration of the repository's settings by default."""
    return RunResult(
        started=started,
        ended=started + timedelta(minutes=16, seconds=36),
        configuration=configuration or create_run_configuration(load_settings(REPOSITORY_ROOT), 388),
        model_tokens=tuple(model_tokens),
        question_results=tuple(question_results),
    )


@pytest.fixture
def create_cited_answer():
    """The function that creates a final message of query from a short description."""
    return create_cited_answer_message


@pytest.fixture
def create_question():
    """The function that creates the result of one question with given scores."""
    return create_question_result


@pytest.fixture
def create_run():
    """The function that creates a run result of given question results."""
    return create_run_result
