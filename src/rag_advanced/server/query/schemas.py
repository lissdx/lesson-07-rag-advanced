"""The HTTP/SSE contract of the server, its one owner.

POST /api/query takes a JSON object, QueryRequestBody: question and access_level, both texts,
and no other field. A refused request gets status 422 and QueryRefusal, {"detail": "<line>"},
before any event: the line of the schema, or of check_query_request of the query application.

An accepted request gets one response of type text/event-stream. Each event is one SSE
message whose data is one JSON object; its field type names it:

  start   question, access_level   the request as the server received it; always first
  note    text                     a line about the run, shown below its start; a run may send none
  stage   name, duration_ms        a step of the pipeline, sent when it ends
  answer  text, sources            the whole cited answer; ends a successful run
  error   message                  a short message; ends a failed run

A stream sends start, then a note when the run gives one, then one stage per step as it
ends, then answer. Its last event is answer or error, and the server ends the response
after it. An error may come after any event, the start included, or before the start. The
server writes nothing else: no traceback, no path, no setting.
"""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field


class QueryRequestBody(BaseModel):
    """The body of POST /api/query."""

    model_config = ConfigDict(extra="forbid", strict=True)
    question: str
    access_level: str


class QueryRefusal(BaseModel):
    """The body of a refused request, status 422."""

    detail: str


class StartEvent(BaseModel):
    type: Literal["start"] = "start"
    question: str
    access_level: str


class NoteEvent(BaseModel):
    type: Literal["note"] = "note"
    text: str


class StageEvent(BaseModel):
    type: Literal["stage"] = "stage"
    name: str
    duration_ms: int


class AnswerEvent(BaseModel):
    type: Literal["answer"] = "answer"
    text: str
    sources: list[str]


class ErrorEvent(BaseModel):
    type: Literal["error"] = "error"
    message: str


QueryRunEvent = Annotated[StartEvent | NoteEvent | StageEvent | AnswerEvent, Field(discriminator="type")]
QueryStreamEvent = Annotated[
    StartEvent | NoteEvent | StageEvent | AnswerEvent | ErrorEvent, Field(discriminator="type")
]
