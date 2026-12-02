"""The command eval-report: the tables and comparisons of the saved results files, without a new run.

    uv run python -m evals.report                                  # every configuration of evals/results/
    uv run python -m evals.report --compare <file> <file>          # the two configurations of two files

It reads every results file directly in the folder, groups the runs into
configurations (design D8), and prints Markdown, so that evals/RESULTS.md
takes the tables as they are printed. It calls no model, does not connect to
Weaviate and writes no file.
"""

import argparse
import json
import sys
import tomllib
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from evals.judging.judge_results import JUDGE_NAMES
from evals.question_set import ANSWERABLE_CATEGORIES, REFUSAL_CATEGORIES
from evals.results_file import QuestionRecord, ResultsFileError, RunRecord, read_results_file
from evals.run_summary import (
    ALL_CATEGORIES,
    METRIC_NAMES,
    SCORE_NAMES,
    RunMetrics,
    create_run_metrics,
    format_mean,
    metric_value,
)
from evals.scoring.retrieval_scoring import DROP_OUT_STEPS
from rag_advanced.settings import apply_parameters, load_settings

_DISAGREEMENT_THRESHOLD = 0.5  # context relevance below it disagrees with a question found in the kept files
_COLLECTIONS_NOTE = (
    "The two configurations were measured on different collections: each collection has the subjects that its own "
    "ingest tagged, so a difference may come from the subjects as well as from the chunking."
)
_SCORE_CATEGORIES = (ALL_CATEGORIES, *ANSWERABLE_CATEGORIES)


@dataclass(frozen=True)
class Configuration:
    """The runs with one configuration (design D8), numbered by the start of the first of them."""

    number: int
    configuration: Mapping[str, Any]  # the configuration object of the first run's file
    run_records: tuple[RunRecord, ...]  # in the order of their start

    @property
    def name(self) -> str:
        return f"C{self.number}"


class ComparisonError(Exception):
    """Two configurations that cannot be compared."""


def main() -> int:
    arguments = _parse_arguments()
    try:
        settings = load_settings()
        if arguments.results is not None:
            settings = apply_parameters(settings, "evals", {"results": arguments.results})
    except (FileNotFoundError, tomllib.TOMLDecodeError, ValidationError) as error:
        print(f"settings: {error}", file=sys.stderr)
        return 1
    folder = settings.evals.defaults.results
    paths = sorted(folder.glob("*.json")) if folder.is_dir() else []
    if not paths:
        print(f"results: no results file in {folder}", file=sys.stderr)
        return 1
    try:
        run_records = [read_results_file(path) for path in paths]
    except ResultsFileError as error:
        print(f"results: {error}", file=sys.stderr)
        return 1
    configurations = group_configurations(run_records)
    if arguments.compare is None:
        print(format_configuration_tables(configurations))
        return 0
    try:
        first, second = (_configuration_of(Path(path), configurations, folder) for path in arguments.compare)
        comparison = format_comparison(first, second)
    except ComparisonError as error:
        print(f"results: {error}", file=sys.stderr)
        return 1
    print(f"{format_configuration_list(configurations)}\n\n{comparison}")
    return 0


def group_configurations(run_records: Sequence[RunRecord]) -> tuple[Configuration, ...]:
    """Group the runs whose configurations are equal but for the test set's path; number them by first start."""
    groups: dict[str, list[RunRecord]] = {}
    for record in sorted(run_records, key=lambda record: (record.started, str(record.path))):
        groups.setdefault(_configuration_key(record.configuration), []).append(record)
    return tuple(
        Configuration(number, records[0].configuration, tuple(records))
        for number, records in enumerate(groups.values(), start=1)
    )


def format_configuration_list(configurations: Sequence[Configuration]) -> str:
    """The table of the configurations: what each was measured with, and its results files."""
    rows = []
    for configuration in configurations:
        data = configuration.configuration
        rows.append(
            [
                configuration.name,
                data["collection"]["name"],
                str(data["collection"]["chunk_count"]),
                ", ".join(f"{key}={_value(value)}" for key, value in data["parameters"].items()),
                ", ".join(f"{step} {_step_model(model)}" for step, model in data["query_steps"].items()),
                ", ".join(f"{name} {_step_model(model)}" for name, model in data["judges"].items()),
                data["questions"]["path"],
                str(len(configuration.run_records)),
                ", ".join(record.path.name for record in configuration.run_records),
            ]
        )
    headers = ["Configuration", "Collection", "Chunks", "Run parameters", "Query steps", "Judges", "Test set", "Runs"]
    return "## Configurations\n\n" + _table([*headers, "Results files"], rows)


def format_configuration_tables(configurations: Sequence[Configuration]) -> str:
    """The table of the configurations, then for each its means and spreads, its counts per run, its disagreements."""
    sections = [format_configuration_list(configurations)]
    for configuration in configurations:
        metrics = [create_run_metrics(record) for record in configuration.run_records]
        sections.append(
            "\n\n".join(
                [
                    f"## {configuration.name}",
                    _table(["Metric", *_SCORE_CATEGORIES], _score_rows(metrics)),
                    _table(["Per run", "Mean (lowest–highest)"], _count_rows(configuration, metrics)),
                    _disagreements(configuration),
                ]
            )
        )
    return "\n\n".join(sections)


def format_comparison(first: Configuration, second: Configuration) -> str:
    """The comparison of two configurations: what differs, every metric on all questions and without repairs."""
    if first.configuration["questions"]["sha256"] != second.configuration["questions"]["sha256"]:
        raise ComparisonError(f"cannot compare: {first.name} and {second.name} ran on different test sets")
    lines = [f"## {first.name} against {second.name}", "", *_differences(first, second)]
    if first.configuration["collection"]["name"] != second.configuration["collection"]["name"]:
        lines.extend(["", _COLLECTIONS_NOTE])
    headers = ["Metric", "Category", first.name, second.name, f"{second.name} − {first.name}"]
    unrepaired = _unrepaired_question_ids(first, second)
    first_all = [create_run_metrics(record) for record in first.run_records]
    second_all = [create_run_metrics(record) for record in second.run_records]
    first_unrepaired = [create_run_metrics(record, unrepaired) for record in first.run_records]
    second_unrepaired = [create_run_metrics(record, unrepaired) for record in second.run_records]
    return "\n".join(
        [
            *lines,
            "",
            "### All questions",
            "",
            _table(headers, _comparison_rows(first_all, second_all)),
            "",
            f"### Without repairs ({len(unrepaired)} questions)",
            "",
            _table(headers, _comparison_rows(first_unrepaired, second_unrepaired)),
            "",
            "### Questions whose scores differ",
            "",
            _question_differences(first, second),
        ]
    )


def _configuration_of(path: Path, configurations: Sequence[Configuration], folder: Path) -> Configuration:
    for configuration in configurations:
        if any(record.path.resolve() == path.resolve() for record in configuration.run_records):
            return configuration
    raise ComparisonError(f"{path} is not a results file of {folder}")


def _configuration_key(configuration: Mapping[str, Any]) -> str:
    """The configuration without the test set's path: the test set is told by its fingerprint."""
    key = dict(configuration)
    key["questions"] = {"sha256": configuration["questions"]["sha256"]}
    return json.dumps(key, sort_keys=True)


def _spread(values: Sequence[float | None], format_value: Callable[[float], str] = format_mean) -> str:
    """`<mean> (<lowest>–<highest>)` of the runs that have a value; `-` with none."""
    present = [value for value in values if value is not None]
    if not present:
        return "-"
    return f"{format_value(sum(present) / len(present))} ({format_value(min(present))}–{format_value(max(present))})"


def _count_spread(values: Sequence[int]) -> str:
    return f"{sum(values) / len(values):,.1f} ({min(values):,}–{max(values):,})"


def _score_rows(metrics: Sequence[RunMetrics]) -> list[list[str]]:
    return [
        [metric, *(_spread([run.means[metric][category] for run in metrics]) for category in _SCORE_CATEGORIES)]
        for metric in METRIC_NAMES
    ]


def _counts(metrics: RunMetrics) -> list[tuple[str, int]]:
    """The counts of one run, as (label, count)."""
    return [
        ("Failed questions", metrics.failed_count),
        *((f"Missing scores: {name}", metrics.missing_scores[name]) for name in SCORE_NAMES),
        *((f"Refused: {category}", metrics.refused[category][0]) for category in (ALL_CATEGORIES, *REFUSAL_CATEGORIES)),
        ("Refused citing a source", metrics.refused_citing_a_source),
        ("Leaks", metrics.leak_count),
        ("Questions with a repair", metrics.repaired_count),
        ("Subject filter retries", metrics.subject_filter_retries),
        *((f"Drop-out: {step}", metrics.drop_out_points[step]) for step in DROP_OUT_STEPS),
    ]


def _count_rows(configuration: Configuration, metrics: Sequence[RunMetrics]) -> list[list[str]]:
    per_run = [_counts(run) for run in metrics]
    rows = [[label, _count_spread([counts[index][1] for counts in per_run])] for index, (label, _) in enumerate(per_run[0])]
    models = sorted({tokens.model for record in configuration.run_records for tokens in record.model_tokens})
    for model in models:
        for field in ("input_tokens", "output_tokens", "reasoning_tokens"):
            values = [
                sum(getattr(tokens, field) for tokens in record.model_tokens if tokens.model == model)
                for record in configuration.run_records
            ]
            rows.append([f"Tokens: {model} {field.removesuffix('_tokens')}", _count_spread(values)])
    return rows


def _disagreements(configuration: Configuration) -> str:
    """The questions on which Recall@k on the kept files and context relevance disagree, counted per run (D9)."""
    by_question: dict[str, list[QuestionRecord]] = {}
    for record in configuration.run_records:
        for question in record.question_records:
            if not question.failed and not question.expect_refusal:
                by_question.setdefault(question.question_id, []).append(question)
    rows = []
    for question_id, questions in by_question.items():
        disagreeing = sum(1 for question in questions if _disagrees(question))
        if disagreeing:
            rows.append(
                [
                    question_id,
                    questions[0].category,
                    f"{disagreeing} of {len(configuration.run_records)}",
                    _mean_of([question.kept_recall for question in questions]),
                    _mean_of([question.judge_scores.get("context_relevance") for question in questions]),
                ]
            )
    if not rows:
        return "No question disagrees: Recall@k on the kept files and context relevance agree in every run."
    return _table(["Question", "Category", "Runs disagreeing", "Found in kept files", "Context relevance"], rows)


def _disagrees(question: QuestionRecord) -> bool:
    relevance = question.judge_scores.get("context_relevance")
    if relevance is None or question.kept_recall is None:
        return False
    found = question.kept_recall == 1
    return (found and relevance < _DISAGREEMENT_THRESHOLD) or (not found and relevance >= _DISAGREEMENT_THRESHOLD)


def _differences(first: Configuration, second: Configuration) -> list[str]:
    a, b = first.configuration, second.configuration
    lines = [
        f"- {name}: {_value(a['parameters'].get(name))} → {_value(b['parameters'].get(name))}"
        for name in dict.fromkeys([*a["parameters"], *b["parameters"]])
        if a["parameters"].get(name) != b["parameters"].get(name)
    ]
    for group in ("query_steps", "judges"):
        for name in dict.fromkeys([*a[group], *b[group]]):
            if a[group].get(name) != b[group].get(name):
                lines.append(f"- {name}: {_step_model(a[group].get(name))} → {_step_model(b[group].get(name))}")
    for field in ("name", "chunk_count"):
        if a["collection"][field] != b["collection"][field]:
            label = "collection" if field == "name" else "chunks"
            lines.append(f"- {label}: {a['collection'][field]} → {b['collection'][field]}")
    return lines or ["- nothing but the runs"]


def _comparison_rows(first: Sequence[RunMetrics], second: Sequence[RunMetrics]) -> list[list[str]]:
    rows = []
    for metric in METRIC_NAMES:
        for category in _SCORE_CATEGORIES:
            first_values = [run.means[metric][category] for run in first]
            second_values = [run.means[metric][category] for run in second]
            rows.append(
                [metric, category, _spread(first_values), _spread(second_values), _difference(first_values, second_values)]
            )
    first_counts = [_counts(run) for run in first]
    second_counts = [_counts(run) for run in second]
    for index, (label, _) in enumerate(first_counts[0]):
        first_values = [counts[index][1] for counts in first_counts]
        second_values = [counts[index][1] for counts in second_counts]
        rows.append([label, ALL_CATEGORIES, _count_spread(first_values), _count_spread(second_values), _count_difference(first_values, second_values)])
    return rows


def _difference(first_values: Sequence[float | None], second_values: Sequence[float | None]) -> str:
    first_present = [value for value in first_values if value is not None]
    second_present = [value for value in second_values if value is not None]
    if not first_present or not second_present:
        return "-"
    return f"{sum(second_present) / len(second_present) - sum(first_present) / len(first_present):+.2f}"


def _count_difference(first_values: Sequence[int], second_values: Sequence[int]) -> str:
    return f"{sum(second_values) / len(second_values) - sum(first_values) / len(first_values):+,.1f}"


def _unrepaired_question_ids(first: Configuration, second: Configuration) -> set[str]:
    """The questions that had no repair in any run of either configuration."""
    questions = [
        question
        for configuration in (first, second)
        for record in configuration.run_records
        for question in record.question_records
    ]
    repaired = {question.question_id for question in questions if question.repaired}
    return {question.question_id for question in questions} - repaired


def _question_differences(first: Configuration, second: Configuration) -> str:
    """Per category, the questions whose mean Recall@k on the kept files or mean judge score differs."""
    first_means = _question_means(first)
    second_means = _question_means(second)
    rows = []
    for question_id, (category, means) in first_means.items():
        other = second_means.get(question_id)
        if other is None:
            continue
        for metric in ("kept_recall", *JUDGE_NAMES):
            a, b = means.get(metric), other[1].get(metric)
            if a is not None and b is not None and round(a, 6) != round(b, 6):
                rows.append([question_id, category, metric, format_mean(a), format_mean(b)])
    if not rows:
        return "No question's scores differ."
    rows.sort(key=lambda row: (row[1], row[0]))
    return _table(["Question", "Category", "Metric", first.name, second.name], rows)


def _question_means(configuration: Configuration) -> dict[str, tuple[str, dict[str, float]]]:
    values: dict[str, tuple[str, dict[str, list[float]]]] = {}
    for record in configuration.run_records:
        for question in record.question_records:
            if question.failed or question.expect_refusal:
                continue
            category, by_metric = values.setdefault(question.question_id, (question.category, {}))
            for metric in ("kept_recall", *JUDGE_NAMES):
                value = metric_value(question, metric)
                if value is not None:
                    by_metric.setdefault(metric, []).append(value)
    return {
        question_id: (category, {metric: sum(found) / len(found) for metric, found in by_metric.items()})
        for question_id, (category, by_metric) in values.items()
    }


def _mean_of(values: Sequence[float | None]) -> str:
    present = [value for value in values if value is not None]
    return format_mean(sum(present) / len(present)) if present else "-"


def _step_model(step_model: Mapping[str, Any] | None) -> str:
    if step_model is None:
        return "-"
    effort = step_model["reasoning_effort"]
    return f"{step_model['model']} ({effort})" if effort else step_model["model"]


def _value(value: Any) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    return str(value)


def _table(headers: Sequence[str], rows: Sequence[Sequence[str]]) -> str:
    lines = [f"| {' | '.join(headers)} |", f"| {' | '.join('---' for _ in headers)} |"]
    lines.extend(f"| {' | '.join(row)} |" for row in rows)
    return "\n".join(lines)


def _parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="eval-report",
        description="Print the tables and comparisons of the saved results files, as Markdown, without a new run.",
    )
    parser.add_argument("--results", type=Path, help="the folder of the results files ([evals.defaults])")
    parser.add_argument(
        "--compare",
        nargs=2,
        metavar="RESULTS_FILE",
        help="two results files; compares the configurations they belong to",
    )
    return parser.parse_args()


if __name__ == "__main__":
    sys.exit(main())
