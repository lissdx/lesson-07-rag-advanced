"""Tests of POST /api/query: the stream of a run, the refusals, the failures and the delivery of each stage."""

import json
import socket
import threading
import time
from collections.abc import AsyncIterator

import httpx
import pytest
import uvicorn
from fastapi.testclient import TestClient

from rag_advanced.query.query_pipeline.shared.query_request import QueryRequest
from rag_advanced.server.main import app
from rag_advanced.server.query import sample_query_execution
from rag_advanced.server.query.query_execution import QueryExecution
from rag_advanced.server.query.router import RUN_FAILED_MESSAGE, query_execution
from rag_advanced.server.query.schemas import QueryRunEvent, StartEvent

QUESTION = "How do promotions work?"
STAGES = [
    ("query-embedding", 400),
    ("subject-planning", 300),
    ("retrieval", 500),
    ("reranking", 900),
    ("answering", 1400),
    ("citation", 300),
]
SAMPLE_TYPES = ["start", "note", *(["stage"] * len(STAGES)), "answer"]
BROKEN_INDEX = "the index at /srv/secret/index is broken"


class FailingQueryExecution(QueryExecution):
    """Reports its start, then fails."""

    async def run(self, query_request: QueryRequest) -> AsyncIterator[QueryRunEvent]:
        yield StartEvent(question=query_request.question, access_level=query_request.access_level)
        raise RuntimeError(BROKEN_INDEX)


class FailingBeforeStartQueryExecution(QueryExecution):
    """Fails before it reports anything."""

    async def run(self, query_request: QueryRequest) -> AsyncIterator[QueryRunEvent]:
        raise RuntimeError(BROKEN_INDEX)
        yield StartEvent(question=query_request.question, access_level=query_request.access_level)  # never reached


def events_of(lines) -> list[dict]:
    """The JSON data of each SSE message of a stream, in order."""
    return [json.loads(line.removeprefix("data:")) for line in lines if line.startswith("data:")]


@pytest.fixture
def client(monkeypatch):
    """A client of the app, with no OpenAI key in the environment and no wait in the sample run."""
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    async def no_wait(seconds: float) -> None:
        pass

    monkeypatch.setattr(sample_query_execution, "sleep", no_wait)
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides = {}


def stream(client: TestClient, body: dict) -> tuple[int, str, str]:
    """The status, the content type and the whole text of the answer to `body`."""
    with client.stream("POST", "/api/query", json=body) as response:
        text = "\n".join(response.iter_lines())
    return response.status_code, response.headers["content-type"], text


@pytest.mark.parametrize("access_level", ["employee", "manager"])
def test_query_router_streams_the_sample_run_for_each_access_level(client, access_level):
    status, content_type, text = stream(client, {"question": QUESTION, "access_level": access_level})
    events = events_of(text.splitlines())

    assert status == 200
    assert content_type.startswith("text/event-stream")
    assert [event["type"] for event in events] == SAMPLE_TYPES
    assert events[0] == {"type": "start", "question": QUESTION, "access_level": access_level}
    assert events[1]["text"] == "Demonstration run: the steps and their durations are a sample; no pipeline ran."
    assert [(event["name"], event["duration_ms"]) for event in events[2:8]] == STAGES
    assert events[-1]["sources"] == ["handbook/severance.md", "handbook/making-a-career.md"]
    assert events[-1]["text"].startswith(
        "**Demonstration answer:** the server wrote it from sample data; no RAG pipeline ran. "
        f"Access level: `{access_level}`. Question: How do promotions work\\?\n\n"
    )


@pytest.mark.parametrize(
    ("content", "line"),
    [
        ("not json", "invalid request: the body is not a JSON object"),
        (json.dumps([QUESTION]), "invalid request: the body is not a JSON object"),
        (json.dumps({"question": QUESTION}), "invalid request: field 'access_level' is missing"),
        (
            json.dumps({"question": QUESTION, "access_level": "employee", "id": "r1"}),
            "invalid request: field 'id' is not allowed; the fields are question, access_level",
        ),
        (json.dumps({"question": 5, "access_level": "employee"}), "invalid request: 'question' must be a text"),
        (
            json.dumps({"question": QUESTION, "access_level": "guest"}),
            "access denied: access level 'guest' is not one of employee, manager",
        ),
        (
            json.dumps({"question": "   ", "access_level": "employee"}),
            "invalid request: 'question' must be a text that is not empty",
        ),
    ],
    ids=["not-json", "not-an-object", "missing-field", "another-field", "not-a-text", "unknown-access-level", "blank"],
)
def test_query_router_refuses_a_request_before_any_event(client, content, line):
    response = client.post("/api/query", content=content, headers={"Content-Type": "application/json"})

    assert response.status_code == 422
    assert response.headers["content-type"].startswith("application/json")
    assert response.json() == {"detail": line}


def test_query_router_ends_a_failed_run_with_an_error_event(client):
    app.dependency_overrides[query_execution] = FailingQueryExecution

    status, _, text = stream(client, {"question": QUESTION, "access_level": "employee"})
    events = events_of(text.splitlines())

    assert status == 200
    assert events == [
        {"type": "start", "question": QUESTION, "access_level": "employee"},
        {"type": "error", "message": RUN_FAILED_MESSAGE},
    ]
    assert "secret" not in text
    assert "Traceback" not in text


def test_query_router_sends_only_the_error_when_the_run_fails_before_its_start(client):
    app.dependency_overrides[query_execution] = FailingBeforeStartQueryExecution

    _, _, text = stream(client, {"question": QUESTION, "access_level": "employee"})

    assert events_of(text.splitlines()) == [{"type": "error", "message": RUN_FAILED_MESSAGE}]
    assert "secret" not in text


def test_query_router_answers_requests_in_a_row_independently(client):
    first = events_of(stream(client, {"question": "First?", "access_level": "employee"})[2].splitlines())
    second = events_of(stream(client, {"question": "Second?", "access_level": "manager"})[2].splitlines())

    assert [event["type"] for event in first] == SAMPLE_TYPES
    assert [event["type"] for event in second] == SAMPLE_TYPES
    assert first[0] == {"type": "start", "question": "First?", "access_level": "employee"}
    assert second[0] == {"type": "start", "question": "Second?", "access_level": "manager"}
    assert "Access level: `employee`. Question: First\\?" in first[-1]["text"]
    assert "Access level: `manager`. Question: Second\\?" in second[-1]["text"]


@pytest.fixture
def server_address(monkeypatch):
    """The address of the app served by Uvicorn in a thread, on a free port of 127.0.0.1, with the sample's waits."""
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    deadline = time.monotonic() + 10
    while not server.started:
        if time.monotonic() > deadline:
            raise RuntimeError("the server did not start within 10 seconds")
        time.sleep(0.05)
    try:
        yield f"http://127.0.0.1:{port}"
    finally:
        server.should_exit = True
        thread.join(timeout=10)


def test_query_router_delivers_each_stage_as_it_ends_through_a_running_server(server_address):
    arrivals = []
    body = {"question": QUESTION, "access_level": "employee"}
    with httpx.stream("POST", f"{server_address}/api/query", json=body, timeout=30) as response:
        for line in response.iter_lines():
            if line.startswith("data:"):
                arrivals.append((json.loads(line.removeprefix("data:")), time.monotonic()))

    events = [event for event, _ in arrivals]
    times = [arrived for _, arrived in arrivals]
    assert [event["type"] for event in events] == SAMPLE_TYPES
    for index in range(2, 2 + len(STAGES)):
        assert times[index] - times[index - 1] >= events[index]["duration_ms"] / 1000 - 0.05
    assert times[-1] - times[0] >= 3.7
