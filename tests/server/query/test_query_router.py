"""Tests of POST /api/query: the stream of a run, the refusals, the failures, the delivery of each stage, and the
server's health while a run proceeds."""

import json
import socket
import threading
import time
from collections.abc import AsyncIterator, Iterator
from contextlib import contextmanager

import httpx
import pytest
import uvicorn
from fastapi.testclient import TestClient

from rag_advanced.query.query_pipeline.shared.query_request import QueryRequest
from rag_advanced.server.main import app
from rag_advanced.server.query.query_execution import QueryExecution
from rag_advanced.server.query.router import RUN_FAILED_MESSAGE, query_execution
from rag_advanced.server.query.schemas import QueryRunEvent, StartEvent

QUESTION = "How do promotions work?"
# The steps of the default pipeline of settings.toml, in its order; written here only, to pin them.
DEFAULT_STEPS = ["query-embedding", "subject-planning", "retrieval", "reranking", "answering", "citation"]
RUN_TYPES = ["start", *(["stage"] * len(DEFAULT_STEPS)), "answer"]
BROKEN_INDEX = "the index at /srv/secret/index is broken"
STUB_SOURCES = ["handbook/severance.md", "handbook/making-a-career.md"]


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


def stream(client: TestClient, body: dict) -> tuple[int, str, str]:
    """The status, the content type and the whole text of the answer to `body`."""
    with client.stream("POST", "/api/query", json=body) as response:
        text = "\n".join(response.iter_lines())
    return response.status_code, response.headers["content-type"], text


@pytest.mark.parametrize("access_level", ["employee", "manager"])
def test_query_router_streams_the_pipeline_run_for_each_access_level(client, stub_answer, access_level):
    status, content_type, text = stream(client, {"question": QUESTION, "access_level": access_level})
    events = events_of(text.splitlines())

    assert status == 200
    assert content_type.startswith("text/event-stream")
    assert [event["type"] for event in events] == RUN_TYPES
    assert events[0] == {"type": "start", "question": QUESTION, "access_level": access_level}
    assert [event["name"] for event in events[1:-1]] == DEFAULT_STEPS
    assert all(isinstance(event["duration_ms"], int) for event in events[1:-1])
    assert events[-1] == {"type": "answer", "text": stub_answer, "sources": STUB_SOURCES}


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


def test_query_router_ends_a_run_whose_step_fails_with_an_error_event(
    query_resources_opener, replace_strategy, failing_once_reranking_strategy, secret_failure, caplog
):
    query_resources_opener.query_resources = replace_strategy(
        query_resources_opener.query_resources, reranking=failing_once_reranking_strategy
    )
    body = {"question": QUESTION, "access_level": "employee"}

    with TestClient(app) as client:
        _, _, failed_text = stream(client, body)
        _, _, next_text = stream(client, body)
    failed_events = events_of(failed_text.splitlines())

    assert [event["type"] for event in failed_events] == ["start", "stage", "stage", "stage", "error"]
    assert [event["name"] for event in failed_events[1:4]] == DEFAULT_STEPS[:3]
    assert failed_events[-1] == {"type": "error", "message": RUN_FAILED_MESSAGE}
    assert "secret" not in failed_text
    assert "Traceback" not in failed_text
    assert secret_failure in caplog.text
    assert [event["type"] for event in events_of(next_text.splitlines())] == RUN_TYPES


def test_query_router_answers_requests_in_a_row_independently(client):
    first = events_of(stream(client, {"question": "First?", "access_level": "employee"})[2].splitlines())
    second = events_of(stream(client, {"question": "Second?", "access_level": "manager"})[2].splitlines())

    assert [event["type"] for event in first] == RUN_TYPES
    assert [event["type"] for event in second] == RUN_TYPES
    assert first[0] == {"type": "start", "question": "First?", "access_level": "employee"}
    assert second[0] == {"type": "start", "question": "Second?", "access_level": "manager"}
    assert [event["name"] for event in first[1:-1]] == DEFAULT_STEPS
    assert [event["name"] for event in second[1:-1]] == DEFAULT_STEPS


@contextmanager
def served_app() -> Iterator[str]:
    """The app served by Uvicorn in a thread, on a free port of 127.0.0.1; its address."""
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


def test_query_router_delivers_each_stage_as_it_ends_through_a_running_server(
    query_resources_opener, replace_strategy, sleeping_answering_strategy
):
    query_resources_opener.query_resources = replace_strategy(
        query_resources_opener.query_resources, answering=sleeping_answering_strategy
    )
    arrivals = []
    body = {"question": QUESTION, "access_level": "employee"}

    with served_app() as address:
        with httpx.stream("POST", f"{address}/api/query", json=body, timeout=30) as response:
            for line in response.iter_lines():
                if line.startswith("data:"):
                    arrivals.append((json.loads(line.removeprefix("data:")), time.monotonic()))

    events = [event for event, _ in arrivals]
    arrived = {event.get("name", event["type"]): time for event, time in arrivals}
    sleep_ms = sleeping_answering_strategy.seconds * 1000
    assert [event["type"] for event in events] == RUN_TYPES
    assert arrived["answering"] - arrived["reranking"] >= sleeping_answering_strategy.seconds - 0.05
    assert next(event for event in events if event.get("name") == "answering")["duration_ms"] >= sleep_ms


def test_query_router_answers_health_while_a_run_proceeds(
    query_resources_opener, replace_strategy, blocking_answering_strategy
):
    query_resources_opener.query_resources = replace_strategy(
        query_resources_opener.query_resources, answering=blocking_answering_strategy
    )
    run_events: list[dict] = []
    body = {"question": QUESTION, "access_level": "employee"}

    with served_app() as address:

        def read_run() -> None:
            with httpx.stream("POST", f"{address}/api/query", json=body, timeout=30) as response:
                run_events.extend(events_of(response.iter_lines()))

        reader = threading.Thread(target=read_run)
        reader.start()
        assert blocking_answering_strategy.started.wait(timeout=10)
        asked = time.monotonic()
        health = httpx.get(f"{address}/health", timeout=2)
        answered_after = time.monotonic() - asked
        blocking_answering_strategy.release.set()
        reader.join(timeout=10)

    assert health.status_code == 200
    assert health.json() == {"status": "ok"}
    assert answered_after < 2
    assert [event["type"] for event in run_events] == RUN_TYPES
