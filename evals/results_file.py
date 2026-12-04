"""The results file of a run: its one owner, which writes it and reads it back (design D10, D18, D19).

`write_results_file` writes one JSON file per run, named by the UTC start of
the run. `read_results_file` reads it into a `RunRecord`, the values the
summary and `eval-report` need; anything else is refused with the file's name.
The configuration of a run comes from its settings, never from a message.
"""

import hashlib
import json
import os
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from evals.judging.judge_results import JUDGE_NAMES, REFUSAL_CHECK_NAME, JudgeResult, RefusalResult
from evals.question_set import EvalQuestion
from evals.scoring.access_checking import Leak
from evals.scoring.retrieval_scoring import FileListScores, RetrievalScores
from evals.token_counting import ModelTokens
from rag_advanced.db.collection_definition import CollectionKind, collection_name_of
from rag_advanced.query.query_pipeline.processors.planning.subject_planning_processor_handler import vector_planner_name
from rag_advanced.query.query_pipeline.shared.messages.cited_answer_message import CitedAnswerMessage
from rag_advanced.settings import Settings

RESULTS_FORMAT = 1
_FILE_TIME_FORM = "%Y-%m-%dT%H-%M-%SZ"
_JSON_TIME_FORM = "%Y-%m-%dT%H:%M:%SZ"


@dataclass(frozen=True)
class StepModel:
    """The model of a query step, a judge or the refusal check, with its reasoning effort; None for none."""

    model: str
    reasoning_effort: str | None


@dataclass(frozen=True)
class RunConfiguration:
    """What a run was measured with, taken from its settings."""

    parameters: Mapping[str, Any]  # the run parameters of [query.defaults]
    query_steps: tuple[tuple[str, StepModel], ...]  # in the order of RunDescription.models
    judges: tuple[tuple[str, StepModel], ...]  # the three judges, then the refusal check
    questions_path: str
    questions_sha256: str
    collection_name: str
    chunk_count: int


@dataclass(frozen=True)
class QuestionFailure:
    step: str  # the message of the PipelineRunError, which names the failed handler
    reason: str


@dataclass(frozen=True)
class QuestionResult:
    """Everything the eval found for one question of one run."""

    eval_question: EvalQuestion
    failure: QuestionFailure | None
    cited_answer: CitedAnswerMessage | None  # None when the question failed
    retrieval_scores: RetrievalScores | None  # answerable questions only
    judge_results: Mapping[str, JudgeResult] | None  # by JUDGE_NAMES; answerable questions only
    refusal_result: RefusalResult | None  # refusal questions only
    leaks: tuple[Leak, ...]


@dataclass(frozen=True)
class RunResult:
    started: datetime  # UTC
    ended: datetime  # UTC
    configuration: RunConfiguration
    model_tokens: tuple[ModelTokens, ...]
    question_results: tuple[QuestionResult, ...]


@dataclass(frozen=True)
class QuestionRecord:
    """The values of one question that the summary and eval-report read."""

    question_id: str
    category: str
    expect_refusal: bool
    failed: bool
    candidate_recall: int | None  # None for a refusal question and a failed one
    candidate_mrr: float | None
    kept_recall: int | None
    kept_mrr: float | None
    judge_scores: Mapping[str, float | None]  # by JUDGE_NAMES, None for a missing score; empty without judges
    refused: bool | None  # refusal questions only; None when missing
    refused_citing_a_source: bool
    missing_scores: tuple[str, ...]  # names of the judges, or "refusal", whose score is missing
    leak_count: int
    repaired: bool  # a repair of the rewriting or the reranking
    subject_filter_retries: int
    drop_out_points: tuple[str, ...]  # the step of each expected source


@dataclass(frozen=True)
class RunRecord:
    path: Path
    started: str
    ended: str
    configuration: Mapping[str, Any]  # the configuration object of the file
    model_tokens: tuple[ModelTokens, ...]
    question_records: tuple[QuestionRecord, ...]


class ResultsFileError(Exception):
    """A results file that cannot be read; the message names the file."""


def create_run_configuration(settings: Settings, chunk_count: int) -> RunConfiguration:
    """Return the configuration of a run, every value from its settings (design D19)."""
    query = settings.query
    evals = settings.evals
    questions_path = evals.defaults.questions
    try:
        shown_path = str(questions_path.relative_to(settings.base_dir))
    except ValueError:
        shown_path = str(questions_path)
    return RunConfiguration(
        parameters=query.defaults.model_dump(),
        # In the order of the steps: the query embedding runs before the vector planner (stage 8 design D14).
        query_steps=(
            ("rewriting", StepModel(query.rewriting.model, query.rewriting.reasoning_effort)),
            ("embedding", StepModel(settings.embedding.model, None)),
            ("planning", StepModel(vector_planner_name(settings), None)),
            ("reranking", StepModel(query.reranking.model, query.reranking.reasoning_effort)),
            ("answering", StepModel(query.answering.model, query.answering.reasoning_effort)),
        ),
        judges=tuple(
            (name, StepModel(getattr(evals, name).model, getattr(evals, name).reasoning_effort))
            for name in (*JUDGE_NAMES, REFUSAL_CHECK_NAME)
        ),
        questions_path=shown_path,
        questions_sha256=hashlib.sha256(questions_path.read_bytes()).hexdigest(),
        collection_name=collection_name_of(settings.weaviate, CollectionKind.CHUNKS),
        chunk_count=chunk_count,
    )


def write_results_file(run_result: RunResult, results_folder: Path) -> Path:
    """Write the run's file whole, named by its UTC start, with -2, -3, ... when the name exists; return its path."""
    results_folder.mkdir(parents=True, exist_ok=True)
    name = run_result.started.strftime(_FILE_TIME_FORM)
    path = results_folder / f"{name}.json"
    number = 2
    while path.exists():
        path = results_folder / f"{name}-{number}.json"
        number += 1
    temporary_path = results_folder / f".{path.name}.tmp"
    temporary_path.write_text(json.dumps(create_results_data(run_result), indent=2, ensure_ascii=False) + "\n")
    os.replace(temporary_path, path)
    return path


def read_results_file(path: Path) -> RunRecord:
    """Return the record of a results file; raise ResultsFileError, naming the file, for anything else."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise ResultsFileError(f"{path}: not JSON: {error}") from error
    if not isinstance(data, dict) or data.get("format") != RESULTS_FORMAT:
        found = data.get("format") if isinstance(data, dict) else None
        raise ResultsFileError(f"{path}: format {found} is not {RESULTS_FORMAT}")
    try:
        return create_run_record(data, path)
    except (KeyError, TypeError, ValueError) as error:
        raise ResultsFileError(f"{path}: {type(error).__name__}: {error}") from error


def create_results_data(run_result: RunResult) -> dict[str, Any]:
    """Return the JSON object of a run's results file."""
    configuration = run_result.configuration
    return {
        "format": RESULTS_FORMAT,
        "started": run_result.started.strftime(_JSON_TIME_FORM),
        "ended": run_result.ended.strftime(_JSON_TIME_FORM),
        "configuration": {
            "parameters": dict(configuration.parameters),
            "query_steps": {step: _step_model_data(model) for step, model in configuration.query_steps},
            "judges": {name: _step_model_data(model) for name, model in configuration.judges},
            "questions": {"path": configuration.questions_path, "sha256": configuration.questions_sha256},
            "collection": {"name": configuration.collection_name, "chunk_count": configuration.chunk_count},
        },
        "tokens": [
            {
                "model": tokens.model,
                "calls": tokens.calls,
                "input_tokens": tokens.input_tokens,
                "output_tokens": tokens.output_tokens,
                "reasoning_tokens": tokens.reasoning_tokens,
            }
            for tokens in run_result.model_tokens
        ],
        "questions": [_question_data(question_result) for question_result in run_result.question_results],
    }


def create_run_record(data: Mapping[str, Any], path: Path) -> RunRecord:
    """Return the record of the JSON object of a results file."""
    return RunRecord(
        path=path,
        started=data["started"],
        ended=data["ended"],
        configuration=data["configuration"],
        model_tokens=tuple(
            ModelTokens(
                tokens["model"],
                tokens["calls"],
                tokens["input_tokens"],
                tokens["output_tokens"],
                tokens["reasoning_tokens"],
            )
            for tokens in data["tokens"]
        ),
        question_records=tuple(_question_record(question) for question in data["questions"]),
    )


def _step_model_data(step_model: StepModel) -> dict[str, Any]:
    return {"model": step_model.model, "reasoning_effort": step_model.reasoning_effort}


def _question_data(question_result: QuestionResult) -> dict[str, Any]:
    eval_question = question_result.eval_question
    cited_answer = question_result.cited_answer
    data: dict[str, Any] = {
        "id": eval_question.question_id,
        "category": eval_question.category,
        "access_level": eval_question.access_level,
        "groups": [group.value for group in cited_answer.metadata.groups] if cited_answer else None,
        "expect_refusal": eval_question.expect_refusal,
        "recency_range": dict(eval_question.updated) if eval_question.updated is not None else None,
        "failure": (
            {"step": question_result.failure.step, "reason": question_result.failure.reason}
            if question_result.failure
            else None
        ),
        "rewriting": None,
        "search_queries": [],
        "reranking": None,
        "answer": None,
        "citations": None,
        "retrieval": _retrieval_data(question_result.retrieval_scores),
        "judges": (
            {name: _judge_data(question_result.judge_results[name]) for name in JUDGE_NAMES}
            if question_result.judge_results is not None
            else None
        ),
        "refusal": None,
        "leaks": [
            {"source": leak.source, "audience": leak.audience, "place": leak.place} for leak in question_result.leaks
        ],
    }
    if cited_answer is not None:
        data.update(_found_data(cited_answer))
    refusal_result = question_result.refusal_result
    if refusal_result is not None:
        data["refusal"] = {
            "refused": refusal_result.refused,
            "reason": refusal_result.reason,
            "missing_reason": refusal_result.missing_reason,
            "cited_sources": list(cited_answer.citations.sources) if cited_answer else [],
        }
    return data


def _found_data(cited_answer: CitedAnswerMessage) -> dict[str, Any]:
    """What query found for a question: the search queries, the kept chunks, the repairs, the answer, the citations."""
    rewriting = cited_answer.rewriting
    reranking = cited_answer.reranking
    return {
        "rewriting": (
            {"returned": list(rewriting.returned), "kept": list(rewriting.kept), "repairs": list(rewriting.repairs)}
            if rewriting
            else None
        ),
        "search_queries": [
            {
                "text": retrieved.search_query.text,
                "subjects": [subject.name for subject in retrieved.search_query.subjects],
                "similarities": {subject.name: subject.similarity for subject in retrieved.search_query.subjects},
                "no_subjects_reason": retrieved.search_query.no_subjects_reason,
                "subject_filter_retry": (
                    {
                        "subjects": list(retrieved.subject_filter_retry.subjects),
                        "candidate_count": retrieved.subject_filter_retry.candidate_count,
                    }
                    if retrieved.subject_filter_retry
                    else None
                ),
                "candidates": [
                    {
                        "rank": chunk.rank,
                        "source": chunk.source,
                        "audience": chunk.audience.value,
                        "last_updated": chunk.last_updated.isoformat(),
                    }
                    for chunk in retrieved.candidates
                ],
            }
            for retrieved in cited_answer.search_queries
        ],
        "reranking": {
            "candidate_count": reranking.candidate_count,
            "kept": [
                {
                    "source": chunk.source,
                    "audience": chunk.audience.value,
                    "last_updated": chunk.last_updated.isoformat(),
                    "text": chunk.text,
                }
                for chunk in reranking.kept
            ],
            "repairs": list(reranking.repairs),
        },
        "answer": cited_answer.answer,
        "citations": {"sources": list(cited_answer.citations.sources), "unknown": list(cited_answer.citations.unknown)},
    }


def _retrieval_data(retrieval_scores: RetrievalScores | None) -> dict[str, Any] | None:
    if retrieval_scores is None:
        return None
    return {
        "candidate_files": _file_list_data(retrieval_scores.candidate_files),
        "kept_files": _file_list_data(retrieval_scores.kept_files),
        "drop_out_points": [{"source": source, "step": step} for source, step in retrieval_scores.drop_out_points],
    }


def _file_list_data(scores: FileListScores) -> dict[str, Any]:
    return {
        "k": scores.k,
        "files": [{"source": ranked.source, "rank": ranked.rank} for ranked in scores.files],
        "recall": scores.recall,
        "mrr": scores.mrr,
    }


def _judge_data(judge_result: JudgeResult) -> dict[str, Any]:
    return {
        "score": judge_result.score,
        "missing_reason": judge_result.missing_reason,
        "item_count": judge_result.item_count,
        "failed_items": list(judge_result.failed_items),
    }


def _question_record(question: Mapping[str, Any]) -> QuestionRecord:
    retrieval = question["retrieval"]
    judges = question["judges"] or {}
    refusal = question["refusal"]
    missing_scores = [name for name in JUDGE_NAMES if name in judges and judges[name]["score"] is None]
    if refusal is not None and refusal["refused"] is None:
        missing_scores.append(REFUSAL_CHECK_NAME)
    repairs = [*(question["rewriting"] or {}).get("repairs", ()), *(question["reranking"] or {}).get("repairs", ())]
    return QuestionRecord(
        question_id=question["id"],
        category=question["category"],
        expect_refusal=question["expect_refusal"],
        failed=question["failure"] is not None,
        candidate_recall=retrieval["candidate_files"]["recall"] if retrieval else None,
        candidate_mrr=retrieval["candidate_files"]["mrr"] if retrieval else None,
        kept_recall=retrieval["kept_files"]["recall"] if retrieval else None,
        kept_mrr=retrieval["kept_files"]["mrr"] if retrieval else None,
        judge_scores={name: judges[name]["score"] for name in JUDGE_NAMES if name in judges},
        refused=refusal["refused"] if refusal else None,
        refused_citing_a_source=bool(refusal and refusal["refused"] and refusal["cited_sources"]),
        missing_scores=tuple(missing_scores),
        leak_count=len(question["leaks"]),
        repaired=bool(repairs),
        subject_filter_retries=sum(
            1 for search_query in question["search_queries"] if search_query["subject_filter_retry"] is not None
        ),
        drop_out_points=tuple(point["step"] for point in retrieval["drop_out_points"]) if retrieval else (),
    )
