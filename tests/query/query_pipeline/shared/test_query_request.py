"""Tests of the check of a query request and of the first message it turns into."""

from datetime import date
from pathlib import Path

import pytest

from rag_advanced.db.chunk_database import RecencyRange
from rag_advanced.db.collection_definition import Audience
from rag_advanced.query.query_pipeline.shared.query_request import (
    AccessDeniedError,
    AccessSettingsError,
    InvalidRequestError,
    check_access_settings,
    check_query_request,
    create_question_message,
)
from rag_advanced.settings import Access, apply_parameters, load_settings

REPOSITORY_ROOT = Path(__file__).parents[4]
ACCESS = Access(employee=("all",), manager=("all", "manager"))
QUESTION = "How do promotions work?"
RUN_PARAMETERS = (
    "search, rewriting, rewriting_max_queries, planner_max_subjects, planner_sector, planner_min_subjects, "
    "retrieve_n, top_k"
)


def request(**fields) -> dict:
    """A valid request of an employee, with `fields` set; a field set to None is left out."""
    data = {"question": QUESTION, "access_level": "employee", **fields}
    return {name: value for name, value in data.items() if value is not None}


@pytest.mark.parametrize(
    ("given", "line"),
    [
        ([QUESTION], "access denied: the request is not a JSON object"),
        ("How do promotions work?", "access denied: the request is not a JSON object"),
        (None, "access denied: the request is not a JSON object"),
        ({"access_level": "employee"}, "access denied: the request has no 'question'"),
        ({"question": QUESTION}, "access denied: the request has no 'access_level'"),
        (request(access_level="guest"), "access denied: access level 'guest' is not one of employee, manager"),
        (request(access_level=5), "access denied: access level 5 is not one of employee, manager"),
    ],
    ids=["a-list", "a-text", "null", "no-question", "no-access-level", "unknown-access-level", "access-level-not-text"],
)
def test_check_query_request_denies_access(given, line):
    with pytest.raises(AccessDeniedError) as refused:
        check_query_request(given, ACCESS)
    assert str(refused.value) == line


@pytest.mark.parametrize(
    ("given", "line"),
    [
        (
            request(foo=1),
            "invalid request: field 'foo' is not allowed; the fields are question, access_level, id, updated, parameters",
        ),
        (request(question=""), "invalid request: 'question' must be a text that is not empty"),
        (request(question="   "), "invalid request: 'question' must be a text that is not empty"),
        (request(question=7), "invalid request: 'question' must be a text that is not empty"),
        (request(id=""), "invalid request: 'id' must be a text that is not empty"),
        (request(id=12), "invalid request: 'id' must be a text that is not empty"),
        (request(updated="2025-01-01"), "invalid request: 'updated' must be an object with from and to"),
        (
            request(updated={"since": "2025-01-01"}),
            "invalid request: updated key 'since' is not allowed; the keys are from, to",
        ),
        (request(updated={"from": "2025-13-01"}), "invalid request: updated.from '2025-13-01' is not a date YYYY-MM-DD"),
        (request(updated={"to": "2025-1-5"}), "invalid request: updated.to '2025-1-5' is not a date YYYY-MM-DD"),
        (request(updated={"to": 20250105}), "invalid request: updated.to 20250105 is not a date YYYY-MM-DD"),
        (request(parameters=["top_k"]), "invalid request: 'parameters' must be an object of run parameters"),
        (
            request(parameters={"access_employee": ["all", "manager"]}),
            f"invalid request: 'access_employee' is not a run parameter; the run parameters are {RUN_PARAMETERS}",
        ),
        (
            request(parameters={"embedding_model": "text-embedding-3-small"}),
            f"invalid request: 'embedding_model' is not a run parameter; the run parameters are {RUN_PARAMETERS}",
        ),
    ],
    ids=[
        "unknown-field",
        "empty-question",
        "blank-question",
        "question-not-text",
        "empty-id",
        "id-not-text",
        "updated-not-object",
        "updated-unknown-key",
        "from-not-a-date",
        "to-not-written-yyyy-mm-dd",
        "to-not-text",
        "parameters-not-object",
        "parameter-of-access",
        "parameter-of-embedding",
    ],
)
def test_check_query_request_refuses_an_invalid_request(given, line):
    with pytest.raises(InvalidRequestError) as refused:
        check_query_request(given, ACCESS)
    assert str(refused.value) == line


def test_check_query_request_denies_access_before_it_checks_the_fields():
    with pytest.raises(AccessDeniedError):
        check_query_request(request(access_level="guest", foo=1), ACCESS)


def test_check_query_request_returns_the_request_of_an_employee():
    query_request = check_query_request(request(id="L6_PROMO"), ACCESS)
    assert query_request.request_id == "L6_PROMO"
    assert query_request.question == QUESTION
    assert query_request.access_level == "employee"
    assert query_request.groups == (Audience.ALL,)
    assert query_request.recency_range is None
    assert query_request.parameters == {}


def test_check_query_request_returns_the_groups_of_a_manager():
    assert check_query_request(request(access_level="manager"), ACCESS).groups == (Audience.ALL, Audience.MANAGER)


def test_check_query_request_creates_an_id_when_it_is_left_out():
    request_id = check_query_request(request(), ACCESS).request_id
    assert len(request_id) == 32
    int(request_id, 16)  # hex
    assert check_query_request(request(), ACCESS).request_id != request_id


@pytest.mark.parametrize(
    ("updated", "recency_range"),
    [
        (None, None),
        ({}, None),
        ({"from": "2025-01-01"}, RecencyRange(date(2025, 1, 1), None)),
        ({"to": "2026-06-30"}, RecencyRange(None, date(2026, 6, 30))),
        ({"from": "2025-01-01", "to": "2026-06-30"}, RecencyRange(date(2025, 1, 1), date(2026, 6, 30))),
        ({"from": "2026-06-30", "to": "2025-01-01"}, RecencyRange(date(2026, 6, 30), date(2025, 1, 1))),
    ],
    ids=["absent", "empty", "from-alone", "to-alone", "both", "from-later-than-to"],
)
def test_check_query_request_returns_the_recency_range(updated, recency_range):
    assert check_query_request(request(updated=updated), ACCESS).recency_range == recency_range


def test_check_query_request_passes_the_run_parameters_unchecked_in_value():
    parameters = {"search": "hybrid", "top_k": 0}
    assert check_query_request(request(parameters=parameters), ACCESS).parameters == parameters


def test_check_access_settings_accepts_the_groups_of_the_audience():
    check_access_settings(ACCESS)


def test_check_access_settings_refuses_a_group_that_is_not_an_audience():
    with pytest.raises(AccessSettingsError) as refused:
        check_access_settings(Access(employee=("all",), manager=("all", "managers")))
    assert str(refused.value) == "[access] manager: group 'managers' is not one of all, manager"


def test_create_question_message_returns_the_original_question_as_the_one_search_query():
    settings = load_settings(REPOSITORY_ROOT)
    query_request = check_query_request(request(id="L6_PROMO", updated={"from": "2025-01-01"}), settings.access)
    message = create_question_message(query_request, settings)
    assert message.search_queries == (QUESTION,)
    assert message.rewriting is None
    metadata = message.metadata
    assert (metadata.request_id, metadata.question, metadata.access_level) == ("L6_PROMO", QUESTION, "employee")
    assert metadata.groups == (Audience.ALL,)
    assert metadata.recency_range == RecencyRange(date(2025, 1, 1), None)
    assert metadata.run.parameters == settings.query.defaults
    assert metadata.run.models == (
        ("rewriting", settings.query.rewriting.model),
        ("embedding", settings.embedding.model),
        ("planning", "vector: NovaOpsSubject, sector 0.04"),
        ("reranking", settings.query.reranking.model),
        ("answering", settings.query.answering.model),
    )


def test_create_question_message_names_the_planner_by_the_sector_of_the_request():
    settings = load_settings(REPOSITORY_ROOT)
    query_request = check_query_request(request(parameters={"planner_sector": 0.06}), settings.access)
    assert query_request.parameters == {"planner_sector": 0.06}
    run_settings = apply_parameters(settings, "query", query_request.parameters)
    models = dict(create_question_message(query_request, run_settings).metadata.run.models)
    assert models["planning"] == "vector: NovaOpsSubject, sector 0.06"


def test_check_query_request_keeps_the_planner_minimum_among_its_parameters():
    settings = load_settings(REPOSITORY_ROOT)
    query_request = check_query_request(request(parameters={"planner_min_subjects": 1}), settings.access)
    assert query_request.parameters == {"planner_min_subjects": 1}
    run_settings = apply_parameters(settings, "query", query_request.parameters)
    assert create_question_message(query_request, run_settings).metadata.run.parameters.planner_min_subjects == 1


def test_create_question_message_holds_the_default_planner_minimum_in_the_description_of_the_run():
    settings = load_settings(REPOSITORY_ROOT)
    query_request = check_query_request(request(), settings.access)
    assert create_question_message(query_request, settings).metadata.run.parameters.planner_min_subjects == 2
