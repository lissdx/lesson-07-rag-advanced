"""The check of a query request and the first message it turns into.

A request is a JSON object: `question` and `access_level` are required; `id`,
`updated` and `parameters` may be given. The command `query` and the eval of
stage 4 both pass every request through `check_query_request` and
`create_question_message`, so a request enters the pipeline in one way only.
"""

import re
import uuid
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date
from typing import Any

from rag_advanced.db.chunk_database import RecencyRange
from rag_advanced.db.collection_definition import Audience
from rag_advanced.query.query_pipeline.processors.planning.subject_planning_processor_handler import vector_planner_name
from rag_advanced.query.query_pipeline.shared.messages.question_message import QuestionMessage
from rag_advanced.query.query_pipeline.shared.messages.request_metadata import RequestMetadata, RunDescription
from rag_advanced.settings import Access, QueryDefaults, Settings

_REQUEST_FIELDS = ("question", "access_level", "id", "updated", "parameters")
_UPDATED_KEYS = ("from", "to")
# The date form of a request, YYYY-MM-DD. It repeats the rule of the frontmatter check of ingest (design D14).
_DATE_FORM = re.compile(r"\d{4}-\d{2}-\d{2}")


class AccessSettingsError(Exception):
    """[access] of settings.toml names a group that is not a value of Audience."""


class RequestRefusedError(Exception):
    """A request the query does not answer; str(error) is the whole line to show."""


class AccessDeniedError(RequestRefusedError):
    """The request is not an object, lacks the question or the access level, or names an unknown access level."""

    def __init__(self, reason: str) -> None:
        super().__init__(f"access denied: {reason}")


class InvalidRequestError(RequestRefusedError):
    """The request has a field, a value or a run parameter the query does not take."""

    def __init__(self, reason: str) -> None:
        super().__init__(f"invalid request: {reason}")


@dataclass(frozen=True)
class QueryRequest:
    """A checked request: what goes into the metadata of its message, and its run parameters as given."""

    request_id: str
    question: str
    access_level: str
    groups: tuple[Audience, ...]
    recency_range: RecencyRange | None
    parameters: Mapping[str, Any]


def check_access_settings(access_settings: Access) -> None:
    """Raise AccessSettingsError for the first group of [access], in its order, that is not a value of Audience."""
    audience_names = [audience.value for audience in Audience]
    for access_level, groups in access_settings.model_dump().items():
        for group in groups:
            if group not in audience_names:
                raise AccessSettingsError(
                    f"[access] {access_level}: group {group!r} is not one of {', '.join(audience_names)}"
                )


def check_query_request(request: object, access_settings: Access) -> QueryRequest:
    """Return the checked request, or raise AccessDeniedError or InvalidRequestError at its first problem."""
    groups_by_access_level = access_settings.model_dump()
    if not isinstance(request, dict):
        raise AccessDeniedError("the request is not a JSON object")
    for name in ("question", "access_level"):
        if name not in request:
            raise AccessDeniedError(f"the request has no {name!r}")
    access_level = request["access_level"]
    if not isinstance(access_level, str) or access_level not in groups_by_access_level:
        raise AccessDeniedError(f"access level {access_level!r} is not one of {', '.join(groups_by_access_level)}")

    for name in request:
        if name not in _REQUEST_FIELDS:
            raise InvalidRequestError(f"field {name!r} is not allowed; the fields are {', '.join(_REQUEST_FIELDS)}")
    question = request["question"]
    if not isinstance(question, str) or not question.strip():
        raise InvalidRequestError("'question' must be a text that is not empty")
    request_id = request.get("id", uuid.uuid4().hex)
    if not isinstance(request_id, str) or not request_id:
        raise InvalidRequestError("'id' must be a text that is not empty")
    recency_range = _recency_range_of(request.get("updated"))
    parameters = _parameters_of(request.get("parameters", {}))

    groups = tuple(Audience(group) for group in groups_by_access_level[access_level])
    return QueryRequest(request_id, question, access_level, groups, recency_range, parameters)


def create_question_message(query_request: QueryRequest, settings: Settings) -> QuestionMessage:
    """Return the first message of a request: its metadata, and the original question as the one search query."""
    query_settings = settings.query
    # In the order of the steps: the query embedding runs before the vector planner (stage 8 design D14).
    run = RunDescription(
        parameters=query_settings.defaults,
        models=(
            ("rewriting", query_settings.rewriting.model),
            ("embedding", settings.embedding.model),
            ("planning", vector_planner_name(settings)),
            ("reranking", query_settings.reranking.model),
            ("answering", query_settings.answering.model),
        ),
    )
    metadata = RequestMetadata(
        request_id=query_request.request_id,
        question=query_request.question,
        access_level=query_request.access_level,
        groups=query_request.groups,
        recency_range=query_request.recency_range,
        run=run,
    )
    return QuestionMessage(metadata=metadata, search_queries=(query_request.question,), rewriting=None)


def _recency_range_of(updated: object) -> RecencyRange | None:
    """The recency range of `updated`; None when it is left out or holds neither key."""
    if updated is None:
        return None
    if not isinstance(updated, dict):
        raise InvalidRequestError("'updated' must be an object with from and to")
    for key in updated:
        if key not in _UPDATED_KEYS:
            raise InvalidRequestError(f"updated key {key!r} is not allowed; the keys are {', '.join(_UPDATED_KEYS)}")
    if not updated:
        return None
    return RecencyRange(_date_of("from", updated.get("from")), _date_of("to", updated.get("to")))


def _date_of(key: str, value: object) -> date | None:
    """The date of a `YYYY-MM-DD` value; None when the key is left out."""
    if value is None:
        return None
    if isinstance(value, str) and _DATE_FORM.fullmatch(value):
        try:
            return date.fromisoformat(value)
        except ValueError:
            pass
    raise InvalidRequestError(f"updated.{key} {value!r} is not a date YYYY-MM-DD")


def _parameters_of(parameters: object) -> dict[str, Any]:
    """The run parameters as given; their values are checked by apply_parameters of the settings module."""
    if not isinstance(parameters, dict):
        raise InvalidRequestError("'parameters' must be an object of run parameters")
    run_parameter_names = list(QueryDefaults.model_fields)
    for name in parameters:
        if name not in run_parameter_names:
            raise InvalidRequestError(
                f"{name!r} is not a run parameter; the run parameters are {', '.join(run_parameter_names)}"
            )
    return dict(parameters)
