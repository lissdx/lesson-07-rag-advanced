"""Tests of the results file: the configuration from the settings, writing, reading back, and refusing a broken file."""

import hashlib
import json
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path

import pytest

from evals.judging.judge_results import JudgeResult, RefusalResult
from evals.question_set import EvalQuestion
from evals.results_file import (
    QuestionFailure,
    QuestionResult,
    ResultsFileError,
    RunResult,
    StepModel,
    create_run_configuration,
    read_results_file,
    write_results_file,
)
from evals.scoring.access_checking import Leak
from evals.scoring.retrieval_scoring import score_retrieval
from evals.token_counting import ModelTokens
from rag_advanced.db.collection_definition import FoundSubject
from rag_advanced.query.query_pipeline.shared.query_request import check_query_request, create_question_message
from rag_advanced.settings import load_settings

REPOSITORY_ROOT = Path(__file__).parents[2]
SETTINGS = load_settings(REPOSITORY_ROOT)
STARTED = datetime(2026, 12, 2, 8, 15, 4, tzinfo=UTC)
ENDED = datetime(2026, 12, 2, 8, 31, 40, tzinfo=UTC)


def eval_question(question_id: str, category: str, expect_refusal: bool, line_number: int) -> EvalQuestion:
    return EvalQuestion(
        line_number=line_number,
        question_id=question_id,
        access_level="employee",
        question="How much severance do I get?",
        expect_refusal=expect_refusal,
        key_facts=() if expect_refusal else ("The base is 4 weeks of pay", "The cap is 16 weeks"),
        expected_sources=() if expect_refusal else ("handbook/severance.md",),
        category=category,
        updated=None,
    )


def create_run_result(create_cited_answer) -> RunResult:
    answered_question = eval_question("SEV_3YR", "single_fact", False, 1)
    answered = create_cited_answer(
        search_queries=(("handbook/severance.md", "handbook/moonlighting.md"),),
        reranking_repairs=("reranking: dropped 1 repeated id",),
        retried_search_queries=(0,),
    )
    refusal_question = eval_question("UNANSWERABLE_AWS", "unanswerable", True, 3)
    refusal = create_cited_answer(kept=(), cited=("handbook/severance.md",), answer="The documents do not answer it.")
    judge_results = {
        "faithfulness": JudgeResult(1.0, None, 2, ()),
        "context_relevance": JudgeResult(None, "no verdict for c1", 0, ()),
        "completeness": JudgeResult(0.5, None, 2, ("The cap is 16 weeks",)),
    }
    return RunResult(
        started=STARTED,
        ended=ENDED,
        configuration=create_run_configuration(SETTINGS, 388),
        model_tokens=(ModelTokens("gpt-6-luna", 4, 5000, 3000, 2500),),
        question_results=(
            QuestionResult(
                eval_question=answered_question,
                failure=None,
                cited_answer=answered,
                retrieval_scores=score_retrieval(answered_question, answered),
                judge_results=judge_results,
                refusal_result=None,
                leaks=(Leak("manager_playbook/promotion.md", "manager", "candidate"),),
            ),
            QuestionResult(
                eval_question=eval_question("L6_PROMO", "single_fact", False, 2),
                failure=QuestionFailure('pipeline "query": processor "reranking" (stage 5) failed in handle', "OpenAI: lost"),
                cited_answer=None,
                retrieval_scores=None,
                judge_results=None,
                refusal_result=None,
                leaks=(),
            ),
            QuestionResult(
                eval_question=refusal_question,
                failure=None,
                cited_answer=refusal,
                retrieval_scores=None,
                judge_results=None,
                refusal_result=RefusalResult(True, "It says the documents do not answer.", None),
                leaks=(),
            ),
        ),
    )


def test_create_run_configuration_takes_every_value_from_the_settings():
    configuration = create_run_configuration(SETTINGS, 388)
    assert dict(configuration.parameters) == SETTINGS.query.defaults.model_dump()
    assert configuration.parameters["planner_sector"] == 0.04
    assert configuration.parameters["planner_min_subjects"] == 2
    assert configuration.query_steps == (
        ("rewriting", StepModel("gpt-6-luna", "low")),
        ("embedding", StepModel("text-embedding-3-large", None)),
        ("planning", StepModel("vector: NovaOpsSubject, sector 0.04", None)),
        ("reranking", StepModel("gpt-6-luna", "medium")),
        ("answering", StepModel("gpt-6-luna", "medium")),
    )
    assert configuration.judges == tuple(
        (name, StepModel("gpt-6.1-terra", "medium"))
        for name in ("faithfulness", "context_relevance", "completeness", "refusal")
    )
    assert configuration.questions_path == "evals/eval_questions.jsonl"
    questions_bytes = (REPOSITORY_ROOT / "evals" / "eval_questions.jsonl").read_bytes()
    assert configuration.questions_sha256 == hashlib.sha256(questions_bytes).hexdigest()
    assert (configuration.collection_name, configuration.chunk_count) == ("NovaOpsChunk", 388)


def test_create_run_configuration_names_the_steps_and_models_of_the_run_description():
    query_request = check_query_request({"question": "How do promotions work?", "access_level": "employee"}, SETTINGS.access)
    run_description = create_question_message(query_request, SETTINGS).metadata.run
    configuration = create_run_configuration(SETTINGS, 388)
    assert tuple((step, step_model.model) for step, step_model in configuration.query_steps) == run_description.models


def test_write_results_file_names_the_file_by_the_start_and_reads_back(tmp_path, create_cited_answer):
    path = write_results_file(create_run_result(create_cited_answer), tmp_path / "results")
    assert path == tmp_path / "results" / "2026-12-02T08-15-04Z.json"
    record = read_results_file(path)
    assert record.path == path
    assert record.configuration["collection"] == {"name": "NovaOpsChunk", "chunk_count": 388}
    assert record.configuration["judges"]["refusal"] == {"model": "gpt-6.1-terra", "reasoning_effort": "medium"}
    assert record.configuration["query_steps"]["embedding"] == {"model": "text-embedding-3-large", "reasoning_effort": None}
    assert record.configuration["query_steps"]["planning"] == {
        "model": "vector: NovaOpsSubject, sector 0.04",
        "reasoning_effort": None,
    }
    assert list(record.configuration["query_steps"]) == ["rewriting", "embedding", "planning", "reranking", "answering"]
    assert record.configuration["parameters"]["planner_sector"] == 0.04
    assert record.configuration["parameters"]["planner_min_subjects"] == 2
    assert record.model_tokens ==(ModelTokens("gpt-6-luna", 4, 5000, 3000, 2500),)
    answered, failed, refusal = record.question_records
    assert (answered.question_id, answered.failed, answered.kept_recall, answered.kept_mrr) == ("SEV_3YR", False, 1, 1.0)
    assert answered.judge_scores == {"faithfulness": 1.0, "context_relevance": None, "completeness": 0.5}
    assert answered.missing_scores == ("context_relevance",)
    assert (answered.leak_count, answered.repaired, answered.subject_filter_retries) == (1, True, 1)
    assert answered.drop_out_points == ("cited",)
    assert failed.failed is True
    assert failed.kept_recall is None
    assert (refusal.refused, refusal.refused_citing_a_source) == (True, True)


def test_write_results_file_keeps_everything_the_run_measured(tmp_path, create_cited_answer):
    path = write_results_file(create_run_result(create_cited_answer), tmp_path)
    data = json.loads(path.read_text())
    assert data["format"] == 1
    assert (data["started"], data["ended"]) == ("2026-12-02T08:15:04Z", "2026-12-02T08:31:40Z")
    answered, failed, _ = data["questions"]
    assert answered["search_queries"][0]["candidates"][0] == {
        "rank": 1,
        "source": "handbook/severance.md",
        "audience": "all",
        "last_updated": "2024-08-05",
    }
    assert answered["search_queries"][0]["subjects"] == ["severance_and_termination"]
    assert answered["search_queries"][0]["similarities"] == {"severance_and_termination": 0.52}
    assert answered["search_queries"][0]["subject_filter_retry"] == {
        "subjects": ["devices_security_and_systems"],
        "candidate_count": 2,
    }
    assert answered["reranking"]["kept"][0]["text"] == "A passage of handbook/severance.md."
    assert answered["judges"]["completeness"]["failed_items"] == ["The cap is 16 weeks"]
    assert answered["retrieval"]["drop_out_points"] == [{"source": "handbook/severance.md", "step": "cited"}]
    assert failed["failure"] == {
        "step": 'pipeline "query": processor "reranking" (stage 5) failed in handle',
        "reason": "OpenAI: lost",
    }


def test_write_results_file_adds_a_number_to_a_name_that_exists(tmp_path, create_cited_answer):
    run_result = create_run_result(create_cited_answer)
    write_results_file(run_result, tmp_path)
    assert write_results_file(run_result, tmp_path).name == "2026-12-02T08-15-04Z-2.json"
    assert write_results_file(run_result, tmp_path).name == "2026-12-02T08-15-04Z-3.json"


def test_write_results_file_records_the_similarities_in_the_order_of_the_planner(tmp_path, create_cited_answer):
    run_result = create_run_result(create_cited_answer)
    [answered_result, *others] = run_result.question_results
    [retrieved] = answered_result.cited_answer.search_queries
    subjects = (FoundSubject("severance_and_termination", 0.52), FoundSubject("pay_and_benefits", 0.49))
    planned = replace(retrieved, search_query=replace(retrieved.search_query, subjects=subjects))
    cited_answer = replace(answered_result.cited_answer, search_queries=(planned,))
    run_result = replace(run_result, question_results=(replace(answered_result, cited_answer=cited_answer), *others))
    data = json.loads(write_results_file(run_result, tmp_path).read_text())
    [search_query] = data["questions"][0]["search_queries"]
    assert search_query["subjects"] == ["severance_and_termination", "pay_and_benefits"]
    assert list(search_query["similarities"].items()) == [("severance_and_termination", 0.52), ("pay_and_benefits", 0.49)]


def test_read_results_file_reads_a_file_saved_before_the_vector_planner():
    path = REPOSITORY_ROOT / "evals" / "results" / "v1" / "2026-12-02T11-27-21Z.json"
    data = json.loads(path.read_text())
    assert "similarities" not in data["questions"][0]["search_queries"][0]
    record = read_results_file(path)
    assert record.configuration["query_steps"]["planning"] == {"model": "gpt-6-luna", "reasoning_effort": "low"}
    assert "planner_sector" not in record.configuration["parameters"]
    assert "planner_min_subjects" not in record.configuration["parameters"]
    assert len(record.question_records) == 30


def test_read_results_file_reads_a_file_saved_before_the_planner_minimum():
    path = REPOSITORY_ROOT / "evals" / "experiments" / "results-healthy-index" / "2026-12-04T08-00-20Z.json"
    record = read_results_file(path)
    assert record.configuration["parameters"]["planner_sector"] == 0.04
    assert "planner_min_subjects" not in record.configuration["parameters"]
    assert len(record.question_records) == 41


def test_read_results_file_refuses_another_format(tmp_path):
    path = tmp_path / "other.json"
    path.write_text(json.dumps({"format": 2}))
    with pytest.raises(ResultsFileError, match="other.json: format 2 is not 1"):
        read_results_file(path)


def test_read_results_file_refuses_a_file_that_is_not_json(tmp_path):
    path = tmp_path / "broken.json"
    path.write_text("{not json")
    with pytest.raises(ResultsFileError, match="broken.json: not JSON"):
        read_results_file(path)
