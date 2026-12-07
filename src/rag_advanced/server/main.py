"""The FastAPI application of the server, started by make dev-backend at 127.0.0.1:9300.

Its lifespan reads settings.toml once, as the command query does, and keeps it in
app.state.settings; it reads no .env, opens no Weaviate connection and creates no OpenAI
client. GET /health says that the HTTP server works; POST /api/query is query/router.py.
OpenAPI is at /openapi.json and Swagger UI at /docs.
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Literal

from fastapi import FastAPI
from pydantic import BaseModel

from rag_advanced.query.query_pipeline.shared.query_request import check_access_settings
from rag_advanced.server.query.router import router as query_router
from rag_advanced.settings import load_settings


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = load_settings()
    check_access_settings(settings.access)
    app.state.settings = settings
    yield


app = FastAPI(title="NovaOps RAG server", lifespan=lifespan)
app.include_router(query_router)


class HealthStatus(BaseModel):
    status: Literal["ok"] = "ok"


@app.get("/health")
def health() -> HealthStatus:
    return HealthStatus()
