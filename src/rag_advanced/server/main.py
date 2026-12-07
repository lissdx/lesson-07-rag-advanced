"""The FastAPI application of the server, started by make dev-backend at 127.0.0.1:9300.

make dev-backend runs doctor chunks and doctor subjects first and starts the server only when both are ready; the
server makes no start checks of its own. Its lifespan reads settings.toml and checks [access], as the command query
does, installs RunStepSpanProcessor on the global tracer provider, opens the query resources and the task group of
the runs once, and closes them when the server stops. It serves one chat at a time: two runs that overlap may mix
their steps (docs/UI_BRIEF.md, OQ-3). GET /health says that the HTTP server works; POST /api/query is
query/router.py. OpenAPI is at /openapi.json and Swagger UI at /docs.
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Literal

from anyio import create_task_group
from fastapi import FastAPI
from pydantic import BaseModel

from rag_advanced.query.query_pipeline.shared.query_request import check_access_settings
from rag_advanced.server.query.pipeline_query_execution import PipelineQueryExecution
from rag_advanced.server.query.query_resources import open_query_resources
from rag_advanced.server.query.router import router as query_router
from rag_advanced.server.query.run_step_span_processor import install_run_step_span_processor
from rag_advanced.settings import load_settings


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = load_settings()
    check_access_settings(settings.access)
    run_step_span_processor = install_run_step_span_processor()
    with open_query_resources(settings) as query_resources:
        async with create_task_group() as run_task_group:
            app.state.settings = settings
            app.state.query_execution = PipelineQueryExecution(
                settings, query_resources, run_step_span_processor, run_task_group
            )
            yield
            run_task_group.cancel_scope.cancel()


app = FastAPI(title="NovaOps RAG server", lifespan=lifespan)
app.include_router(query_router)


class HealthStatus(BaseModel):
    status: Literal["ok"] = "ok"


@app.get("/health")
def health() -> HealthStatus:
    return HealthStatus()
