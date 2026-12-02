"""The metrics of one run and its summary, printed after the run (Requirement 10).

`create_run_metrics` is the one owner of what a run measured in numbers: the
means per category and the counts. The summary prints them for one run;
`eval-report` takes them run by run and gives their mean and spread.
"""

import textwrap
from collections.abc import Collection, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from evals.judging.judge_results import JUDGE_NAMES, REFUSAL_CHECK_NAME
from evals.question_set import ANSWERABLE_CATEGORIES, REFUSAL_CATEGORIES
from evals.results_file import QuestionRecord, RunRecord, RunResult, create_results_data, create_run_record
from evals.scoring.retrieval_scoring import DROP_OUT_STEPS

ALL_CATEGORIES = "all"
RETRIEVAL_METRIC_NAMES = ("candidate_recall", "candidate_mrr", "kept_recall", "kept_mrr")
METRIC_NAMES = (*RETRIEVAL_METRIC_NAMES, *JUDGE_NAMES)
SCORE_NAMES = (*JUDGE_NAMES, REFUSAL_CHECK_NAME)
_VALUE_COLUMN = 25
_WIDTH = 100  # a line of means per category takes up to 84 characters; only longer values wrap


@dataclass(frozen=True)
class RunMetrics:
    """What one run measured, over the questions it was given."""

    question_count: int
    answerable_count: int
    refusal_count: int
    failed_count: int
    means: Mapping[str, Mapping[str, float | None]]  # metric -> "all" or a category -> mean; None with no question
    refused: Mapping[str, tuple[int, int]]  # "all" or a refusal category -> (refused, answered refusal questions)
    refused_citing_a_source: int
    leak_count: int
    repaired_count: int
    subject_filter_retries: int
    missing_scores: Mapping[str, int]  # by SCORE_NAMES
    drop_out_points: Mapping[str, int]  # by DROP_OUT_STEPS


def create_run_metrics(run_record: RunRecord, question_ids: Collection[str] | None = None) -> RunMetrics:
    """Return the metrics of a run, over all its questions or over the given ones only."""
    records = [
        record
        for record in run_record.question_records
        if question_ids is None or record.question_id in question_ids
    ]
    answered = [record for record in records if not record.failed]
    answerable = [record for record in answered if not record.expect_refusal]
    refusal = [record for record in answered if record.expect_refusal]
    means = {
        metric: {
            category: _mean(answerable, metric, category) for category in (ALL_CATEGORIES, *ANSWERABLE_CATEGORIES)
        }
        for metric in METRIC_NAMES
    }
    refused = {
        category: (
            sum(1 for record in refusal if _in(record, category) and record.refused is True),
            sum(1 for record in refusal if _in(record, category)),
        )
        for category in (ALL_CATEGORIES, *REFUSAL_CATEGORIES)
    }
    return RunMetrics(
        question_count=len(records),
        answerable_count=sum(1 for record in records if not record.expect_refusal),
        refusal_count=sum(1 for record in records if record.expect_refusal),
        failed_count=sum(1 for record in records if record.failed),
        means=means,
        refused=refused,
        refused_citing_a_source=sum(1 for record in refusal if record.refused_citing_a_source),
        leak_count=sum(record.leak_count for record in records),
        repaired_count=sum(1 for record in records if record.repaired),
        subject_filter_retries=sum(record.subject_filter_retries for record in records),
        missing_scores={name: sum(1 for record in records if name in record.missing_scores) for name in SCORE_NAMES},
        drop_out_points={
            step: sum(record.drop_out_points.count(step) for record in records) for step in DROP_OUT_STEPS
        },
    )


def metric_value(record: QuestionRecord, metric: str) -> float | None:
    """The value of one metric for one question; None when it has none (failed, a refusal question, missing)."""
    if metric in RETRIEVAL_METRIC_NAMES:
        return getattr(record, metric)
    return record.judge_scores.get(metric)


def format_run_summary(run_result: RunResult, results_path: Path, run_number: int, runs: int) -> str:
    """The summary of a run in plain text: a label with a colon before each value, the values in one column."""
    record = create_run_record(create_results_data(run_result), results_path)
    metrics = create_run_metrics(record)
    configuration = record.configuration
    parameters = configuration["parameters"]
    lines = [
        *_labelled("Results file:", str(results_path)),
        *_labelled("Run:", f"{run_number} of {runs}, {_time(record.started)} to {_time(record.ended)} UTC"),
        *_labelled(
            "Collection:",
            f"{configuration['collection']['name']}, {configuration['collection']['chunk_count']} chunks",
        ),
        *_labelled("Run parameters:", ", ".join(f"{key}={_value(value)}" for key, value in parameters.items())),
        *_labelled(
            "Test set:",
            f"{configuration['questions']['path']}, {metrics.question_count} questions: "
            f"{metrics.answerable_count} answerable, {metrics.refusal_count} refusal",
        ),
        *_labelled("Failed:", str(metrics.failed_count)),
        *(
            " " * _VALUE_COLUMN + f"{result.eval_question.question_id}: {result.failure.step}: {result.failure.reason}"
            for result in run_result.question_results
            if result.failure is not None
        ),
        "",
        *_labelled(f"Recall@{parameters['retrieve_n']} candidates:", _means(metrics, "candidate_recall")),
        *_labelled("MRR candidates:", _means(metrics, "candidate_mrr")),
        *_labelled(f"Recall@{parameters['top_k']} kept:", _means(metrics, "kept_recall")),
        *_labelled("MRR kept:", _means(metrics, "kept_mrr")),
        *_labelled("Faithfulness:", _means(metrics, "faithfulness")),
        *_labelled("Context relevance:", _means(metrics, "context_relevance")),
        *_labelled("Completeness:", _means(metrics, "completeness")),
        "",
        *_labelled("Refused:", _refused(metrics)),
        *_labelled("Refused citing a source:", str(metrics.refused_citing_a_source)),
        *_labelled("Leaks:", str(metrics.leak_count)),
        *_labelled("Questions with a repair:", str(metrics.repaired_count)),
        *_labelled("Subject filter retries:", str(metrics.subject_filter_retries)),
        *_labelled(
            "Missing scores:",
            ", ".join(f"{name.replace('_', ' ')} {metrics.missing_scores[name]}" for name in SCORE_NAMES),
        ),
        *_token_lines(record),
    ]
    return "\n".join(lines)


def format_mean(value: float | None) -> str:
    """A mean or a score with two decimals; `-` when there is none."""
    return "-" if value is None else f"{value:.2f}"


def _mean(records: list[QuestionRecord], metric: str, category: str) -> float | None:
    values = [
        value
        for record in records
        if _in(record, category) and (value := metric_value(record, metric)) is not None
    ]
    return sum(values) / len(values) if values else None


def _in(record: QuestionRecord, category: str) -> bool:
    return category == ALL_CATEGORIES or record.category == category


def _labelled(label: str, value: str) -> list[str]:
    return textwrap.wrap(
        value,
        width=_WIDTH,
        initial_indent=label.ljust(_VALUE_COLUMN - 1) + " ",
        subsequent_indent=" " * _VALUE_COLUMN,
        break_long_words=False,
        break_on_hyphens=False,
    ) or [label]


def _means(metrics: RunMetrics, metric: str) -> str:
    return "  ".join(
        f"{category} {format_mean(metrics.means[metric][category])}"
        for category in (ALL_CATEGORIES, *ANSWERABLE_CATEGORIES)
    )


def _refused(metrics: RunMetrics) -> str:
    refused, total = metrics.refused[ALL_CATEGORIES]
    by_category = ", ".join(f"{category} {metrics.refused[category][0]} of {metrics.refused[category][1]}" for category in REFUSAL_CATEGORIES)
    return f"{refused} of {total}: {by_category}"


def _token_lines(record: RunRecord) -> list[str]:
    if not record.model_tokens:
        return _labelled("Tokens:", "none")
    lines = []
    for index, tokens in enumerate(record.model_tokens):
        text = (
            f"{tokens.model}: {tokens.calls:,} calls, input {tokens.input_tokens:,}, "
            f"output {tokens.output_tokens:,} (reasoning {tokens.reasoning_tokens:,})"
        )
        lines.append(("Tokens:".ljust(_VALUE_COLUMN) if index == 0 else " " * _VALUE_COLUMN) + text)
    return lines


def _time(json_time: str) -> str:
    """`2026-12-02T08:15:04Z` as `2026-12-02 08:15:04`."""
    return json_time.replace("T", " ").removesuffix("Z")


def _value(value: Any) -> str:
    """A run parameter as settings.toml writes it: true and false in lower case."""
    if isinstance(value, bool):
        return "true" if value else "false"
    return str(value)
