"""Tests of the command eval-report, over results files written in tmp_path."""

import sys
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

import evals.report as eval_report
from evals.report import ComparisonError, format_comparison, format_configuration_tables, group_configurations
from evals.results_file import StepModel, create_run_configuration, read_results_file, write_results_file
from rag_advanced.settings import load_settings

REPOSITORY_ROOT = Path(__file__).parents[2]
BASE = create_run_configuration(load_settings(REPOSITORY_ROOT), 388)
START = datetime(2026, 12, 2, 8, 0, 0, tzinfo=UTC)


def write_runs(folder: Path, create_run, runs, configuration=BASE, first_start: datetime = START):
    """Write one results file per run, each a list of question results; return their records."""
    records = []
    for index, question_results in enumerate(runs):
        run_result = create_run(
            question_results, started=first_start + timedelta(minutes=20 * index), configuration=configuration
        )
        records.append(read_results_file(write_results_file(run_result, folder)))
    return records


def two_question_runs(create_question, kept_recalls, context_relevances=(1.0, 1.0)):
    """Runs of SEV and MOON, with the kept recall of each run as (SEV, MOON)."""
    return [
        [
            create_question("SEV", kept_recall=sev, judge_scores=(1.0, context_relevances[0], 1.0)),
            create_question("MOON", kept_recall=moon, judge_scores=(1.0, context_relevances[1], 1.0)),
        ]
        for sev, moon in kept_recalls
    ]


def test_group_configurations_groups_the_repeats_and_numbers_by_first_start(tmp_path, create_question, create_run):
    other_effort = replace(BASE, judges=(("faithfulness", StepModel("gpt-6.1-terra", "low")), *BASE.judges[1:]))
    other_step = replace(BASE, query_steps=(("rewriting", StepModel("gpt-6-luna", "high")), *BASE.query_steps[1:]))
    other_chunks = replace(BASE, chunk_count=300)
    runs = two_question_runs(create_question, [(1, 1)])
    records = [
        *write_runs(tmp_path, create_run, runs * 3),
        *write_runs(tmp_path, create_run, runs, other_effort, START - timedelta(hours=1)),
        *write_runs(tmp_path, create_run, runs, other_step, START + timedelta(hours=2)),
        *write_runs(tmp_path, create_run, runs, other_chunks, START + timedelta(hours=3)),
    ]
    configurations = group_configurations(records)
    assert [len(configuration.run_records) for configuration in configurations] == [1, 3, 1, 1]
    assert [configuration.number for configuration in configurations] == [1, 2, 3, 4]
    assert configurations[0].configuration["judges"]["faithfulness"]["reasoning_effort"] == "low"


def test_format_configuration_tables_gives_the_mean_and_the_spread(tmp_path, create_question, create_run):
    runs = two_question_runs(create_question, [(1, 0), (1, 1), (1, 0)])
    text = format_configuration_tables(group_configurations(write_runs(tmp_path, create_run, runs)))
    assert "## Configurations" in text
    assert "## C1" in text
    assert "| kept_recall | 0.67 (0.50–1.00) | 0.67 (0.50–1.00) | - | - |" in text
    assert "| Failed questions | 0.0 (0–0) |" in text
    assert "gpt-6-luna (medium)" in text
    assert "gpt-6.1-terra (medium)" in text


def test_format_configuration_tables_lists_the_disagreements_per_run(tmp_path, create_question, create_run):
    runs = [
        [create_question("SEV", kept_recall=1, judge_scores=(1.0, 0.4, 1.0))],
        [create_question("SEV", kept_recall=1, judge_scores=(1.0, 0.3, 1.0))],
        [create_question("SEV", kept_recall=1, judge_scores=(1.0, 0.9, 1.0))],
    ]
    text = format_configuration_tables(group_configurations(write_runs(tmp_path, create_run, runs)))
    assert "| SEV | single_fact | 2 of 3 | 1.00 | 0.53 |" in text


def test_format_comparison_compares_all_questions_and_those_without_repairs(tmp_path, create_question, create_run):
    baseline = write_runs(
        tmp_path / "a",
        create_run,
        [[create_question("SEV", kept_recall=0), create_question("MOON", kept_recall=1, repaired=True)]] * 3,
    )
    lever = write_runs(
        tmp_path / "b",
        create_run,
        [[create_question("SEV", kept_recall=1), create_question("MOON", kept_recall=1)]] * 3,
        replace(BASE, parameters={**BASE.parameters, "top_k": 5}),
        START + timedelta(hours=5),
    )
    first, second = group_configurations([*baseline, *lever])
    text = format_comparison(first, second)
    assert "## C1 against C2" in text
    assert "- top_k: 3 → 5" in text
    assert "| kept_recall | all | 0.50 (0.50–0.50) | 1.00 (1.00–1.00) | +0.50 |" in text
    assert "### Without repairs (1 questions)" in text
    assert "| kept_recall | all | 0.00 (0.00–0.00) | 1.00 (1.00–1.00) | +1.00 |" in text
    assert "| SEV | single_fact | kept_recall | 0.00 | 1.00 |" in text
    assert "subjects" not in text


def test_format_comparison_notes_that_two_collections_have_their_own_subjects(tmp_path, create_question, create_run):
    runs = two_question_runs(create_question, [(1, 1)])
    records = [
        *write_runs(tmp_path, create_run, runs),
        *write_runs(tmp_path, create_run, runs, replace(BASE, collection_name="NovaOpsChunkSentencePacking"), START + timedelta(hours=1)),
    ]
    first, second = group_configurations(records)
    text = format_comparison(first, second)
    assert "- collection: NovaOpsChunk → NovaOpsChunkSentencePacking" in text
    assert "each collection has the subjects that its own ingest tagged" in text


def llm_planner_configuration():
    """The configuration of a run of the LLM planner, as the files of evals/results/ hold it: no planner_sector, no
    planner_min_subjects, and the planning step of gpt-6-luna before the embedding."""
    parameters = {
        name: value for name, value in BASE.parameters.items() if name not in ("planner_sector", "planner_min_subjects")
    }
    steps = dict(BASE.query_steps)
    query_steps = (
        ("rewriting", steps["rewriting"]),
        ("planning", StepModel("gpt-6-luna", "low")),
        ("embedding", steps["embedding"]),
        ("reranking", steps["reranking"]),
        ("answering", steps["answering"]),
    )
    return replace(BASE, parameters=parameters, query_steps=query_steps)


def test_format_comparison_keeps_the_two_planners_apart_and_names_both_differences(
    tmp_path, create_question, create_run
):
    runs = two_question_runs(create_question, [(1, 1)])
    records = [
        *write_runs(tmp_path, create_run, runs * 3, llm_planner_configuration()),
        *write_runs(tmp_path, create_run, runs * 3, BASE, START + timedelta(hours=2)),
    ]
    first, second = group_configurations(records)
    assert [len(configuration.run_records) for configuration in (first, second)] == [3, 3]
    text = format_comparison(first, second)
    assert "- planner_sector: None → 0.04" in text
    assert "- planner_min_subjects: None → 2" in text
    assert "- planning: gpt-6-luna (low) → vector: NovaOpsSubject, sector 0.04" in text


def test_format_comparison_keeps_the_planner_without_a_minimum_apart_and_names_the_minimum(
    tmp_path, create_question, create_run
):
    without_minimum = replace(
        BASE, parameters={name: value for name, value in BASE.parameters.items() if name != "planner_min_subjects"}
    )
    runs = two_question_runs(create_question, [(1, 1)])
    records = [
        *write_runs(tmp_path, create_run, runs, without_minimum),
        *write_runs(tmp_path, create_run, runs, BASE, START + timedelta(hours=1)),
    ]
    first, second = group_configurations(records)
    text = format_comparison(first, second)
    assert "- planner_min_subjects: None → 2" in text
    assert "- planning:" not in text


def test_group_configurations_keeps_two_planner_sectors_apart(tmp_path, create_question, create_run):
    query_steps = tuple(
        (step, StepModel("vector: NovaOpsSubject, sector 0.06", None) if step == "planning" else model)
        for step, model in BASE.query_steps
    )
    other_sector = replace(BASE, parameters={**BASE.parameters, "planner_sector": 0.06}, query_steps=query_steps)
    runs = two_question_runs(create_question, [(1, 1)])
    records = [
        *write_runs(tmp_path, create_run, runs),
        *write_runs(tmp_path, create_run, runs, other_sector, START + timedelta(hours=1)),
    ]
    assert len(group_configurations(records)) == 2


def test_format_comparison_refuses_two_test_sets(tmp_path, create_question, create_run):
    runs = two_question_runs(create_question, [(1, 1)])
    records = [
        *write_runs(tmp_path, create_run, runs),
        *write_runs(tmp_path, create_run, runs, replace(BASE, questions_sha256="0" * 64), START + timedelta(hours=1)),
    ]
    first, second = group_configurations(records)
    with pytest.raises(ComparisonError, match="cannot compare: C1 and C2 ran on different test sets"):
        format_comparison(first, second)


def run_main(monkeypatch, capsys, *arguments: str) -> tuple[int, str, str]:
    monkeypatch.chdir(REPOSITORY_ROOT)
    monkeypatch.setattr(sys, "argv", ["eval-report", *arguments])
    code = eval_report.main()
    captured = capsys.readouterr()
    return code, captured.out, captured.err


def test_main_prints_the_tables_of_a_folder(tmp_path, monkeypatch, capsys, create_question, create_run):
    write_runs(tmp_path, create_run, two_question_runs(create_question, [(1, 1)]))
    code, out, err = run_main(monkeypatch, capsys, "--results", str(tmp_path))
    assert (code, err) == (0, "")
    assert out.startswith("## Configurations")


def test_main_compares_the_configurations_of_two_files(tmp_path, monkeypatch, capsys, create_question, create_run):
    runs = two_question_runs(create_question, [(1, 1)])
    [first] = write_runs(tmp_path, create_run, runs)
    [second] = write_runs(tmp_path, create_run, runs, replace(BASE, parameters={**BASE.parameters, "top_k": 5}), START + timedelta(hours=1))
    code, out, _ = run_main(monkeypatch, capsys, "--results", str(tmp_path), "--compare", str(first.path), str(second.path))
    assert code == 0
    assert "## C1 against C2" in out


def test_main_refuses_a_broken_file(tmp_path, monkeypatch, capsys):
    (tmp_path / "broken.json").write_text("{not json")
    code, _, err = run_main(monkeypatch, capsys, "--results", str(tmp_path))
    assert code == 1
    assert err.startswith("results: ")
    assert "broken.json" in err


def test_main_refuses_an_empty_folder(tmp_path, monkeypatch, capsys):
    code, _, err = run_main(monkeypatch, capsys, "--results", str(tmp_path))
    assert code == 1
    assert err == f"results: no results file in {tmp_path}\n"


def test_main_refuses_a_compare_file_outside_the_folder(tmp_path, monkeypatch, capsys, create_question, create_run):
    [record] = write_runs(tmp_path / "in", create_run, two_question_runs(create_question, [(1, 1)]))
    [outside] = write_runs(tmp_path / "out", create_run, two_question_runs(create_question, [(1, 1)]))
    code, _, err = run_main(
        monkeypatch, capsys, "--results", str(tmp_path / "in"), "--compare", str(record.path), str(outside.path)
    )
    assert code == 1
    assert "is not a results file of" in err
