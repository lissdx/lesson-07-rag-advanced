"""Tests of the FastAPI application of the server: its health, its OpenAPI document, Swagger UI, and no key."""

import json

import pytest
from fastapi.testclient import TestClient

from rag_advanced.server.main import app
from rag_advanced.server.query import sample_query_execution

SCHEMA_NAMES = (
    "QueryRequestBody",
    "QueryRefusal",
    "StartEvent",
    "NoteEvent",
    "StageEvent",
    "AnswerEvent",
    "ErrorEvent",
)


@pytest.fixture
def client(monkeypatch):
    """A client of the app, with no OpenAI key in the environment and no wait in the sample run."""
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    async def no_wait(seconds: float) -> None:
        pass

    monkeypatch.setattr(sample_query_execution, "sleep", no_wait)
    with TestClient(app) as test_client:
        yield test_client


def test_server_main_health_returns_ok(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_server_main_openapi_documents_both_endpoints_and_the_schemas(client):
    document = client.get("/openapi.json").json()

    assert {"/health", "/api/query"} <= set(document["paths"])
    operation = document["paths"]["/api/query"]["post"]
    request_schema = operation["requestBody"]["content"]["application/json"]["schema"]
    assert set(request_schema["properties"]) == {"question", "access_level"}
    assert list(operation["responses"]["422"]["content"]) == ["application/json"]
    assert operation["responses"]["422"]["content"]["application/json"]["schema"]["title"] == "QueryRefusal"
    text = json.dumps(document)
    assert [name for name in SCHEMA_NAMES if f'"{name}"' not in text] == []


def test_server_main_docs_returns_swagger_ui(client):
    response = client.get("/docs")

    assert response.status_code == 200
    assert "swagger-ui" in response.text


def test_server_main_answers_without_an_openai_key(client):
    with client.stream("POST", "/api/query", json={"question": "Q?", "access_level": "employee"}) as response:
        data_lines = [line for line in response.iter_lines() if line.startswith("data:")]

    assert response.status_code == 200
    assert json.loads(data_lines[-1].removeprefix("data:"))["type"] == "answer"
