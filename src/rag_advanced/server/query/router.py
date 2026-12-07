"""POST /api/query: the checked request, its query execution, and the stream of its run.

The transport only: it checks the request before any event, passes it to the query
execution of query_execution(), and writes each event the execution yields as one SSE
message. An exception of the execution becomes the error event, and the exception goes to
the server's log only. In UI stage 6 the query pipeline takes the sample run's place behind
QueryExecution, and the events and the page do not change.
"""

import logging
from collections.abc import AsyncIterable
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.sse import EventSourceResponse
from pydantic import ValidationError

from rag_advanced.query.query_pipeline.shared.query_request import (
    QueryRequest,
    RequestRefusedError,
    check_query_request,
)
from rag_advanced.server.query.query_execution import QueryExecution
from rag_advanced.server.query.sample_query_execution import SampleQueryExecution
from rag_advanced.server.query.schemas import ErrorEvent, QueryRefusal, QueryRequestBody, QueryStreamEvent

router = APIRouter(prefix="/api")
RUN_FAILED_MESSAGE = "The run failed on the server."
_logger = logging.getLogger(__name__)


def query_execution() -> QueryExecution:
    """The query execution of the server: the sample run."""
    return SampleQueryExecution()


async def checked_query_request(request: Request) -> QueryRequest:
    """The request checked by QueryRequestBody, then by check_query_request; HTTPException 422 if refused."""
    try:
        body = QueryRequestBody.model_validate_json(await request.body())
        return check_query_request(body.model_dump(), request.app.state.settings.access)
    except ValidationError as error:
        raise HTTPException(status_code=422, detail=_schema_refusal_line(error)) from None
    except RequestRefusedError as error:
        raise HTTPException(status_code=422, detail=str(error)) from None


def _schema_refusal_line(error: ValidationError) -> str:
    """One line for the first error of QueryRequestBody."""
    first_error = error.errors()[0]
    field_name = ".".join(str(part) for part in first_error["loc"])
    match first_error["type"]:
        case "json_invalid" | "model_type":
            return "invalid request: the body is not a JSON object"
        case "missing":
            return f"invalid request: field '{field_name}' is missing"
        case "extra_forbidden":
            field_names = ", ".join(QueryRequestBody.model_fields)
            return f"invalid request: field '{field_name}' is not allowed; the fields are {field_names}"
        case _:
            return f"invalid request: '{field_name}' must be a text"


@router.post(
    "/query",
    response_class=EventSourceResponse,
    # The refusal is JSON, not an event stream; with "model" FastAPI would file it under the route's media type.
    responses={
        422: {
            "description": "The request is refused before any event.",
            "content": {"application/json": {"schema": QueryRefusal.model_json_schema()}},
        }
    },
    openapi_extra={
        "requestBody": {
            "required": True,
            "content": {"application/json": {"schema": QueryRequestBody.model_json_schema()}},
        }
    },
)
async def stream_query(
    query_request: Annotated[QueryRequest, Depends(checked_query_request)],
    execution: Annotated[QueryExecution, Depends(query_execution)],
) -> AsyncIterable[QueryStreamEvent]:
    try:
        async for event in execution.run(query_request):
            yield event
    except Exception:
        _logger.exception("The run of request %s failed", query_request.request_id)
        yield ErrorEvent(message=RUN_FAILED_MESSAGE)
