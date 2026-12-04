"""Tests of the summary of a run and of the metrics of a run."""

from pathlib import Path

from evals.run_summary import create_run_metrics, format_run_summary
from evals.results_file import create_results_data, create_run_record

RESULTS_PATH = Path("evals/results/2026-12-02T08-15-04Z.json")


def create_mixed_run(create_question, create_run):
    """Seven questions: three answered answerable ones, a failed one, and three refusal questions."""
    return create_run(
        [
            create_question("Q1", judge_scores=(1.0, 1.0, 0.5)),
            create_question(
                "Q2",
                candidate_mrr=0.5,
                kept_recall=0,
                kept_mrr=0.0,
                judge_scores=(0.5, None, 1.0),
                repaired=True,
                retried=True,
                drop_out_point="reranker",
            ),
            create_question("Q3", "cross_source", kept_mrr=0.5, judge_scores=(1.0, 0.5, 0.5), leak_count=1),
            create_question("Q4", "recency", failed=True),
            create_question("Q5", "access", expect_refusal=True, refused=True, cited_sources=("handbook/severance.md",)),
            create_question("Q6", "unanswerable", expect_refusal=True, refused=False),
            create_question("Q7", "recency", expect_refusal=True, refused=None),
        ]
    )


def test_create_run_metrics_returns_the_means_per_category_over_answered_questions(create_question, create_run):
    run_result = create_mixed_run(create_question, create_run)
    metrics = create_run_metrics(create_run_record(create_results_data(run_result), RESULTS_PATH))
    assert (metrics.question_count, metrics.answerable_count, metrics.refusal_count, metrics.failed_count) == (7, 4, 3, 1)
    assert metrics.means["kept_recall"] == {"all": 2 / 3, "single_fact": 0.5, "cross_source": 1.0, "recency": None}
    assert metrics.means["context_relevance"]["all"] == 0.75
    assert metrics.refused == {"all": (1, 3), "access": (1, 1), "unanswerable": (0, 1), "recency": (0, 1)}
    assert metrics.missing_scores == {"faithfulness": 0, "context_relevance": 1, "completeness": 0, "refusal": 1}
    assert metrics.drop_out_points == {"search": 0, "reranker": 1, "answer": 0, "cited": 2}
    assert (metrics.refused_citing_a_source, metrics.leak_count, metrics.repaired_count) == (1, 1, 1)
    assert metrics.subject_filter_retries == 1


def test_create_run_metrics_keeps_only_the_given_questions(create_question, create_run):
    run_result = create_mixed_run(create_question, create_run)
    record = create_run_record(create_results_data(run_result), RESULTS_PATH)
    metrics = create_run_metrics(record, question_ids={"Q1", "Q3"})
    assert metrics.question_count == 2
    assert metrics.means["kept_recall"]["all"] == 1.0


def test_format_run_summary_gives_every_line_of_the_form(create_question, create_run):
    run_result = create_mixed_run(create_question, create_run)
    lines = format_run_summary(run_result, RESULTS_PATH, 1, 3).splitlines()
    assert lines[:3] == [
        "Results file:            evals/results/2026-12-02T08-15-04Z.json",
        "Run:                     1 of 3, 2026-12-02 08:15:04 to 2026-12-02 08:31:40 UTC",
        "Collection:              NovaOpsChunk, 388 chunks",
    ]
    text = "\n".join(lines)
    assert " ".join(text.split()).count("search=vector, rewriting=false, rewriting_max_queries=5,") == 1
    assert "planner_max_subjects=all, planner_sector=0.04, planner_min_subjects=2, retrieve_n=10, top_k=3" in " ".join(
        text.split()
    )
    assert "Test set: evals/eval_questions.jsonl, 7 questions: 4 answerable, 3 refusal" in " ".join(text.split())
    assert "Failed:                  1" in lines
    assert "                         Q4: step: OpenAI: lost" in lines
    assert "Recall@10 candidates:    all 1.00  single_fact 1.00  cross_source 1.00  recency -" in lines
    assert "MRR candidates:          all 0.83  single_fact 0.75  cross_source 1.00  recency -" in lines
    assert "Recall@3 kept:           all 0.67  single_fact 0.50  cross_source 1.00  recency -" in lines
    assert "MRR kept:                all 0.50  single_fact 0.50  cross_source 0.50  recency -" in lines
    assert "Faithfulness:            all 0.83  single_fact 0.75  cross_source 1.00  recency -" in lines
    assert "Context relevance:       all 0.75  single_fact 1.00  cross_source 0.50  recency -" in lines
    assert "Completeness:            all 0.67  single_fact 0.75  cross_source 0.50  recency -" in lines
    assert "Refused:                 1 of 3: access 1 of 1, unanswerable 0 of 1, recency 0 of 1" in lines
    assert "Refused citing a source: 1" in lines
    assert "Leaks:                   1" in lines
    assert "Questions with a repair: 1" in lines
    assert "Subject filter retries:  1" in lines
    assert "Missing scores:          faithfulness 0, context relevance 1, completeness 0, refusal 1" in lines
    assert "Tokens:                  gpt-6-luna: 4 calls, input 812,345, output 905,112 (reasoning 801,220)" in lines
    assert all(len(line) <= 100 for line in lines)


def test_format_run_summary_puts_each_further_model_at_the_value_column(create_question, create_run):
    from evals.token_counting import ModelTokens

    run_result = create_run(
        [create_question("Q1")],
        model_tokens=(ModelTokens("gpt-6-luna", 1, 10, 20, 5), ModelTokens("gpt-6.1-terra", 3, 30, 40, 25)),
    )
    lines = format_run_summary(run_result, RESULTS_PATH, 2, 3).splitlines()
    assert "Tokens:                  gpt-6-luna: 1 calls, input 10, output 20 (reasoning 5)" in lines
    assert "                         gpt-6.1-terra: 3 calls, input 30, output 40 (reasoning 25)" in lines
    assert "Failed:                  0" in lines
