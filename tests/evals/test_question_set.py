"""Tests of the check of the test set: every rule of Requirement 2.2, before any model call."""

import json
from datetime import date
from pathlib import Path

import pytest

from evals.question_set import QuestionSetError, create_eval_request, load_question_set
from rag_advanced.settings import Settings, apply_parameters, load_settings

REPOSITORY_ROOT = Path(__file__).parents[2]


def valid_line(**changes) -> dict:
    """A valid single_fact question; `changes` set or, with None, remove fields."""
    line = {
        "id": "SEV_3YR",
        "access_level": "employee",
        "question": "How much severance do I get?",
        "expect_refusal": False,
        "key_facts": ["The base is 4 weeks of pay"],
        "expected_source": ["handbook/severance.md"],
        "category": "single_fact",
    }
    for name, value in changes.items():
        if value is None:
            line.pop(name, None)
        else:
            line[name] = value
    return line


def settings_for(tmp_path: Path, lines: list[object]) -> Settings:
    """The repository's settings with a test set of `lines` in tmp_path; a str line is written as it is."""
    path = tmp_path / "questions.jsonl"
    path.write_text("".join((line if isinstance(line, str) else json.dumps(line)) + "\n" for line in lines))
    return apply_parameters(load_settings(REPOSITORY_ROOT), "evals", {"questions": path})


def problems_of(tmp_path: Path, lines: list[object]) -> list[str]:
    with pytest.raises(QuestionSetError) as caught:
        load_question_set(settings_for(tmp_path, lines), {})
    return caught.value.problems


def test_load_question_set_returns_the_real_test_set_with_its_checked_requests():
    checked = load_question_set(load_settings(REPOSITORY_ROOT), {"top_k": 5})
    assert len(checked) == 41
    ids = [eval_question.question_id for eval_question, _ in checked]
    assert ids[0] == "SEV_3YR"
    questions = {eval_question.question_id: eval_question for eval_question, _ in checked}
    recency_ids = ["RECENCY_SEV_2024", "RECENCY_SEV_FROM_2025", "RECENCY_PTO_1900"]
    assert [questions[question_id].line_number for question_id in recency_ids] == [28, 29, 30]
    new_ids = [
        "NARROW_COMPANY_UPDATE",
        "NARROW_CORE_HOURS",
        "NARROW_INCIDENT_FIRST_UPDATE",
        "NARROW_RESPONSE_TIME",
        "NARROW_FINANCE_APPROVAL",
        "NARROW_SCORECARD",
        "TOPIC_PREBOARDING_REVIEW",
        "TOPIC_FIRST_30_DAYS",
        "TOPIC_INTERVIEW_RUBRIC",
        "TOPIC_HOME_OFFICE",
        "TOPIC_SPOT_AWARD",
    ]
    assert ids[-11:] == new_ids
    for question_id in new_ids:
        assert questions[question_id].category == "single_fact"
        assert questions[question_id].expect_refusal is False
        assert questions[question_id].updated is None
    assert questions["NARROW_CORE_HOURS"].expected_sources == (
        "handbook/our-rituals.md",
        "handbook/how-we-work.md",
        "handbook/getting-started.md",
    )
    assert questions["NARROW_FINANCE_APPROVAL"].expected_sources == (
        "manager_playbook/fundamental-resources.md",
        "manager_playbook/boundaries.md",
        "manager_playbook/README.md",
        "manager_playbook/hiring.md",
    )
    requests = {eval_question.question_id: query_request for eval_question, query_request in checked}
    assert requests["RECENCY_SEV_2024"].recency_range.date_from == date(2024, 1, 1)
    assert requests["RECENCY_SEV_2024"].recency_range.date_to == date(2024, 12, 31)
    assert requests["RECENCY_SEV_FROM_2025"].recency_range.date_to is None
    assert requests["SEV_3YR"].recency_range is None
    assert requests["SEV_3YR"].parameters == {"top_k": 5}
    assert requests["PROMO_REPORT_MANAGER"].access_level == "manager"


def test_load_question_set_keeps_the_fields_of_a_question(tmp_path):
    ((eval_question, _),) = load_question_set(settings_for(tmp_path, [valid_line()]), {})
    assert eval_question.line_number == 1
    assert eval_question.question_id == "SEV_3YR"
    assert eval_question.key_facts == ("The base is 4 weeks of pay",)
    assert eval_question.expected_sources == ("handbook/severance.md",)
    assert eval_question.expect_refusal is False
    assert eval_question.updated is None


@pytest.mark.parametrize(
    ("line", "problem"),
    [
        ("[1, 2]", "line 1: not a JSON object"),
        ("{not json", "line 1: not a JSON object"),
        (valid_line(category=None), "line 1 (SEV_3YR): field 'category' is missing"),
        (valid_line(source="x"), "line 1 (SEV_3YR): field 'source' is not allowed"),
        (valid_line(updated={"from": "2024-01-01"}), "line 1 (SEV_3YR): 'updated' is only for a recency question"),
        (valid_line(category="recency"), "line 1 (SEV_3YR): a recency question needs 'updated'"),
        (valid_line(id=""), "line 1: 'id' must be a text that is not empty"),
        (valid_line(access_level="guest"), "line 1 (SEV_3YR): access level 'guest' is not one of employee, manager"),
        (valid_line(category="general"), "line 1 (SEV_3YR): category 'general' is not one of"),
        (valid_line(expect_refusal="no"), "line 1 (SEV_3YR): 'expect_refusal' must be true or false"),
        (valid_line(key_facts="one fact"), "line 1 (SEV_3YR): 'key_facts' must be a list of texts"),
        (
            valid_line(expect_refusal=True, key_facts=[], category="access"),
            "line 1 (SEV_3YR): a refusal question has no expected source",
        ),
        (
            valid_line(expect_refusal=True, expected_source=[], category="access"),
            "line 1 (SEV_3YR): a refusal question has no key fact",
        ),
        (
            valid_line(expect_refusal=True, expected_source=[], key_facts=[]),
            "line 1 (SEV_3YR): a refusal question is of category access, unanswerable or recency",
        ),
        (valid_line(expected_source=[]), "line 1 (SEV_3YR): an answerable question needs an expected source"),
        (valid_line(key_facts=[]), "line 1 (SEV_3YR): an answerable question needs a key fact"),
        (
            valid_line(category="access"),
            "line 1 (SEV_3YR): an answerable question is of category single_fact, cross_source or recency",
        ),
        (
            valid_line(expected_source=["handbook/no-such-file.md"]),
            "line 1 (SEV_3YR): expected source 'handbook/no-such-file.md' is not a file",
        ),
        (
            valid_line(expected_source=["severance.md"]),
            "line 1 (SEV_3YR): expected source 'severance.md' is not written <corpus>/<file>",
        ),
        (
            valid_line(category="recency", updated={"since": "2024-01-01"}),
            "line 1 (SEV_3YR): invalid request: updated key 'since' is not allowed",
        ),
    ],
)
def test_load_question_set_refuses_a_line_that_breaks_a_rule(tmp_path, line, problem):
    problems = problems_of(tmp_path, [line])
    assert any(found.startswith(problem) for found in problems), problems


def test_load_question_set_refuses_a_repeated_id(tmp_path):
    problems = problems_of(tmp_path, [valid_line(), valid_line()])
    assert problems == ["line 2 (SEV_3YR): id 'SEV_3YR' is repeated; it is first on line 1"]


def test_load_question_set_reports_every_problem_at_once(tmp_path):
    problems = problems_of(tmp_path, [valid_line(access_level="guest"), "", valid_line(id="OTHER", key_facts=[])])
    assert problems == [
        "line 1 (SEV_3YR): access level 'guest' is not one of employee, manager",
        "line 3 (OTHER): an answerable question needs a key fact",
    ]


def test_load_question_set_refuses_an_empty_test_set(tmp_path):
    assert problems_of(tmp_path, [""]) == ["the test set holds no question"]


def test_load_question_set_refuses_a_missing_file(tmp_path):
    settings = apply_parameters(load_settings(REPOSITORY_ROOT), "evals", {"questions": tmp_path / "missing.jsonl"})
    with pytest.raises(QuestionSetError) as caught:
        load_question_set(settings, {})
    assert caught.value.path == tmp_path / "missing.jsonl"
    assert caught.value.problems[0].startswith("the file cannot be read")


def test_create_eval_request_carries_the_updated_of_a_recency_question(tmp_path):
    line = valid_line(category="recency", updated={"from": "2025-01-01"})
    ((eval_question, _),) = load_question_set(settings_for(tmp_path, [line]), {})
    assert create_eval_request(eval_question, {"top_k": 5}) == {
        "id": "SEV_3YR",
        "question": "How much severance do I get?",
        "access_level": "employee",
        "parameters": {"top_k": 5},
        "updated": {"from": "2025-01-01"},
    }


def test_create_eval_request_has_no_updated_for_another_question(tmp_path):
    ((eval_question, _),) = load_question_set(settings_for(tmp_path, [valid_line()]), {})
    assert "updated" not in create_eval_request(eval_question, {})
