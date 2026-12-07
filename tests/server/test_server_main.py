"""Tests of the FastAPI application of the server: its health, its OpenAPI document, Swagger UI, and its resources."""

import json

from fastapi.testclient import TestClient

from rag_advanced.server.main import app

SCHEMA_NAMES = (
    "QueryRequestBody",
    "QueryRefusal",
    "StartEvent",
    "NoteEvent",
    "StageEvent",
    "AnswerEvent",
    "ErrorEvent",
)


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


def test_server_main_opens_the_query_resources_once_per_start(query_resources_opener):
    with TestClient(app) as client:
        for question in ("First?", "Second?", "Third?"):
            body = {"question": question, "access_level": "employee"}
            with client.stream("POST", "/api/query", json=body) as response:
                assert response.status_code == 200
                list(response.iter_lines())
        assert query_resources_opener.opened == 1
        assert query_resources_opener.closed == 0

    assert query_resources_opener.opened == 1
    assert query_resources_opener.closed == 1
