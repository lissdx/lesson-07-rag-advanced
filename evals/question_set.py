"""The test set: its questions, read from `questions` of [evals.defaults] and checked before any model call.

Each line is one question. `load_question_set` checks every rule of
Requirement 2.2 and reports every problem at once; each question that passes
becomes a request of query, checked by query's own `check_query_request`.
"""

import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any

from rag_advanced.query.query_pipeline.shared.query_request import (
    QueryRequest,
    RequestRefusedError,
    check_query_request,
)
from rag_advanced.settings import Settings

QUESTION_CATEGORIES = ("single_fact", "cross_source", "access", "unanswerable", "recency")
REFUSAL_CATEGORIES = ("access", "unanswerable", "recency")
ANSWERABLE_CATEGORIES = ("single_fact", "cross_source", "recency")
_REQUIRED_FIELDS = ("id", "access_level", "question", "expect_refusal", "key_facts", "expected_source", "category")
_UPDATED_FIELD = "updated"


@dataclass(frozen=True)
class EvalQuestion:
    """One question of the test set, as its line holds it."""

    line_number: int
    question_id: str
    access_level: str
    question: str
    expect_refusal: bool
    key_facts: tuple[str, ...]
    expected_sources: tuple[str, ...]  # each <corpus>/<file>
    category: str
    updated: Mapping[str, str] | None  # only on a recency question


class QuestionSetError(Exception):
    """Every problem of the test set, one per line: 'line <n> (<id>): <problem>'."""

    def __init__(self, path: Path, problems: Sequence[str]) -> None:
        super().__init__("\n".join(problems))
        self.path = path
        self.problems = list(problems)


def load_question_set(
    settings: Settings, run_parameters: Mapping[str, Any]
) -> tuple[tuple[EvalQuestion, QueryRequest], ...]:
    """Return every question of the test set with its checked request; raise QuestionSetError with every problem."""
    path = settings.evals.defaults.questions
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as error:
        raise QuestionSetError(path, [f"the file cannot be read: {error}"]) from error
    access_levels = list(settings.access.model_dump())
    data_folder = settings.ingest.defaults.source
    problems: list[str] = []
    checked: list[tuple[EvalQuestion, QueryRequest]] = []
    first_lines: dict[str, int] = {}
    for line_number, line in enumerate(text.splitlines(), start=1):
        if not line.strip():
            continue
        line_problems, eval_question = _checked_line(line_number, line, access_levels, data_folder)
        if eval_question is not None:
            first_line = first_lines.setdefault(eval_question.question_id, line_number)
            if first_line != line_number:
                line_problems.append(f"id {eval_question.question_id!r} is repeated; it is first on line {first_line}")
        if eval_question is not None and not line_problems:
            try:
                query_request = check_query_request(create_eval_request(eval_question, run_parameters), settings.access)
            except RequestRefusedError as error:
                line_problems.append(str(error))
            else:
                checked.append((eval_question, query_request))
        label = _line_label(line_number, eval_question.question_id if eval_question else _line_id(line))
        problems.extend(f"{label}: {problem}" for problem in line_problems)
    if not problems and not checked:
        problems.append("the test set holds no question")
    if problems:
        raise QuestionSetError(path, problems)
    return tuple(checked)


def create_eval_request(eval_question: EvalQuestion, run_parameters: Mapping[str, Any]) -> dict[str, Any]:
    """Return the request of query for one question: its id, question and access level, its range, the run parameters."""
    request: dict[str, Any] = {
        "id": eval_question.question_id,
        "question": eval_question.question,
        "access_level": eval_question.access_level,
        "parameters": dict(run_parameters),
    }
    if eval_question.updated is not None:
        request[_UPDATED_FIELD] = dict(eval_question.updated)
    return request


def _checked_line(
    line_number: int, line: str, access_levels: Sequence[str], data_folder: Path
) -> tuple[list[str], EvalQuestion | None]:
    """The problems of one line, and its question when its fields have the right types."""
    try:
        fields = json.loads(line)
    except json.JSONDecodeError:
        fields = None
    if not isinstance(fields, dict):
        return ["not a JSON object"], None
    problems: list[str] = []
    for name in _REQUIRED_FIELDS:
        if name not in fields:
            problems.append(f"field {name!r} is missing")
    for name in fields:
        if name not in (*_REQUIRED_FIELDS, _UPDATED_FIELD):
            problems.append(f"field {name!r} is not allowed")
    if problems:
        return problems, None
    type_problems = _type_problems(fields)
    if type_problems:
        return type_problems, None
    eval_question = EvalQuestion(
        line_number=line_number,
        question_id=fields["id"],
        access_level=fields["access_level"],
        question=fields["question"],
        expect_refusal=fields["expect_refusal"],
        key_facts=tuple(fields["key_facts"]),
        expected_sources=tuple(fields["expected_source"]),
        category=fields["category"],
        updated=fields.get(_UPDATED_FIELD),
    )
    return _rule_problems(eval_question, access_levels, data_folder), eval_question


def _type_problems(fields: Mapping[str, Any]) -> list[str]:
    problems = []
    if not isinstance(fields["id"], str) or not fields["id"]:
        problems.append("'id' must be a text that is not empty")
    for name in ("access_level", "question", "category"):
        if not isinstance(fields[name], str):
            problems.append(f"{name!r} must be a text")
    if not isinstance(fields["expect_refusal"], bool):
        problems.append("'expect_refusal' must be true or false")
    for name in ("key_facts", "expected_source"):
        if not isinstance(fields[name], list) or not all(isinstance(item, str) for item in fields[name]):
            problems.append(f"{name!r} must be a list of texts")
    return problems


def _rule_problems(eval_question: EvalQuestion, access_levels: Sequence[str], data_folder: Path) -> list[str]:
    problems = []
    if eval_question.access_level not in access_levels:
        problems.append(f"access level {eval_question.access_level!r} is not one of {', '.join(access_levels)}")
    if eval_question.category not in QUESTION_CATEGORIES:
        problems.append(f"category {eval_question.category!r} is not one of {', '.join(QUESTION_CATEGORIES)}")
    elif eval_question.category == "recency" and eval_question.updated is None:
        problems.append("a recency question needs 'updated'")
    if eval_question.category != "recency" and eval_question.updated is not None:
        problems.append("'updated' is only for a recency question")
    if eval_question.expect_refusal:
        if eval_question.expected_sources:
            problems.append("a refusal question has no expected source")
        if eval_question.key_facts:
            problems.append("a refusal question has no key fact")
        if eval_question.category not in REFUSAL_CATEGORIES:
            problems.append(f"a refusal question is of category {_either(REFUSAL_CATEGORIES)}")
    else:
        if not eval_question.expected_sources:
            problems.append("an answerable question needs an expected source")
        if not eval_question.key_facts:
            problems.append("an answerable question needs a key fact")
        if eval_question.category not in ANSWERABLE_CATEGORIES:
            problems.append(f"an answerable question is of category {_either(ANSWERABLE_CATEGORIES)}")
    for expected_source in eval_question.expected_sources:
        if len(PurePosixPath(expected_source).parts) != 2:
            problems.append(f"expected source {expected_source!r} is not written <corpus>/<file>")
        elif not (data_folder / expected_source).is_file():
            problems.append(f"expected source {expected_source!r} is not a file under {data_folder}")
    return problems


def _either(names: Sequence[str]) -> str:
    return f"{', '.join(names[:-1])} or {names[-1]}"


def _line_id(line: str) -> str | None:
    """The id of a line that is a JSON object with a text id, for the label of its problems."""
    try:
        fields = json.loads(line)
    except json.JSONDecodeError:
        return None
    question_id = fields.get("id") if isinstance(fields, dict) else None
    return question_id if isinstance(question_id, str) and question_id else None


def _line_label(line_number: int, question_id: str | None) -> str:
    return f"line {line_number} ({question_id})" if question_id else f"line {line_number}"
