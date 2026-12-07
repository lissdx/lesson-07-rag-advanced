# Design: UI stage 6, Real answers

## Overview

The server answers each question with the query pipeline. `make dev-backend` first runs `doctor chunks` and `doctor subjects`; only when both say `ready` does it start the server. The server's lifespan opens the costly resources once (the OpenAI client, the two Weaviate connections, the strategies), installs one span processor on the global tracer provider, and opens a task group for the runs. `POST /api/query` keeps its transport of UI stage 5 and passes each checked request to `PipelineQueryExecution`, which builds the pipeline with the query application's functions, unchanged, runs it in the server's task group, and yields a `stage` event for each processor call span that ends, then the cited answer.

The trace is observed for the whole server (`docs/UI_BRIEF.md`, OQ-3): `create_query_pipeline` gives its pipeline no tracer provider, so yapypl uses the global one, and `RunStepSpanProcessor` passes each step to the one run it observes. Runs are taken to come from one chat, one at a time; overlapping runs may mix their steps, a known limit.

```text
make dev-backend
  backend-installed
  uv run --no-sync doctor chunks      ── not ready → make stops, exit 2; the server does not start
  uv run --no-sync doctor subjects    ── not ready → make stops, exit 2
  uv run --no-sync fastapi dev --host 127.0.0.1 --port 9300
     server/main.py lifespan
        load_settings, check_access_settings                       (as in UI stage 5)
        install_run_step_span_processor()  → TracerProvider(RunStepSpanProcessor), the global provider, once
        open_query_resources(settings)     → load_secrets; ChunkDatabase, SubjectDatabase, OpenAIClient;
                                             create_query_strategies; CheckedSubjectCollection with the count
        anyio task group for the runs
        app.state.query_execution = PipelineQueryExecution(settings, resources, processor, run_task_group)

browser ── Vite /api ──> POST /api/query (router.py, unchanged transport)
   PipelineQueryExecution.run(request)
      yield start
      create_question_message; create_query_pipeline(settings, QuestionFeederHandler((message,)),
                                                     CitedAnswerCollectorHandler(), strategies, subjects)
      with processor.observing(stage sender, event loop token):
         run_task_group.start_soon(pipeline.run in its cancel scope)
            yapypl worker thread: call span "processor <name>" ends
               └─ RunStepSpanProcessor.on_end → StageEvent(name, duration_ms) → stage sender
         yield each stage as it arrives
      yield answer (cited answer's text, citations.sources)       or raise → router's error event
```

## How the requirements are read

1. **A step (2.1 to 2.3).** A call span whose attribute `yapypl.handler.role` is `processor` and whose status is not `ERROR`. Its name is the attribute `yapypl.handler.name`; its duration is `end_time − start_time` of the span, in nanoseconds, rounded to the nearest millisecond with Python's `round`.
2. **One run at a time (3).** `RunStepSpanProcessor` observes at most one run: the run that began observing last. A run stops observing when its stream ends, but only if it is still the observed run.
3. **No start check of the server's own (6.3).** The server calls `load_secrets` to put the key into the environment for `OpenAIClient()`, and counts the subjects that `SubjectPlanningProcessorHandler` needs. It checks no collection's existence, definition or content (settled S1).
4. **The answer (4).** The collector of the query application returns a tuple of cited answers; the run's is its first and only one. Its `answer` is sent unchanged; its `citations.sources` are the sources, in their order.
5. **Failures (7).** `pipeline.run()` raises `PipelineRunError` when a handler fails. The execution re-raises it after the last step it reported, and the router of UI stage 5 logs it and sends the error event. Nothing else changes in the router's failure path.

## Research findings

Read on 2026-12-07, from the repository and the installed packages: yapypl `0.1.0`, anyio `4.16.0`, opentelemetry-api and opentelemetry-sdk `1.46.1`, fastapi `0.165.2`, fastapi-cli `0.0.34`, starlette `1.10.0`, uvicorn `0.55.0`, openai `3.61.0`, weaviate-client `4.25.1`. One search of Weaviate's documentation through its documentation server (F7). No web page and no model call.

### F1. How the command `query` builds and runs a pipeline (stage research, item 1)

`main()` of `src/rag_advanced/query/main.py` checks, opens `ChunkDatabase` and `SubjectDatabase` as context managers, calls `check_subject_collection`, opens `OpenAIClient()`, then calls `create_query_strategies(settings, openai_client, chunk_database)`, `create_question_message(query_request, settings)` and `create_query_pipeline(settings, QuestionFeederHandler((question_message,)), CitedAnswerCollectorHandler(), query_strategies, checked_subject_collection)`, and runs `anyio.run(pipeline.run)`. The eval does the same per question (`evals/main.py`, lines 127 to 219). What the server shares: the five functions and two handlers above, `CheckedSubjectCollection` and the database classes, all called as they are. What it does not take: the checks inside `main()`, which `doctor` covers for the server (Requirement 6), and `format_report`. `src/rag_advanced/query/main.py` does not change.

### F2. yapypl's trace and threads (stage research, items 2 and 3)

- **Documented** (README, "Tracing"): one trace per feeder message; one call span per handler call, named `<handler role> <handler name>`, with the attributes `yapypl.handler.role`, `yapypl.handler.name` and others; "A call span measures the handler call, excluding time waiting to receive or send a message"; "Call spans are current in the handler's worker thread"; a failed call "ends with status `ERROR`"; "A pipeline uses the global tracer provider when `run()` starts, unless the application supplies `Pipeline(..., tracer_provider=provider)`"; "The application owns tracing configuration". The attribute keys are a published format: the README's own checks list "the span attribute keys" among "dependencies through a published format".
- **Observed in the installed package, not imported** (`yapypl/_stage/_stage.py`, lines 95 to 120; `yapypl/_tracing/_spans.py`, lines 105 to 128): each handler call runs through `anyio.to_thread.run_sync`, and the call span is started and ended inside that worker thread, around the call. So a span processor's `on_end` runs in the worker thread, before the handler's result is passed on: a step is reported before the next step starts. The docstring says: "No call starts when the run is already cancelled. A cancellation during the call does not stop the wait for the worker thread."
- **The event loop stays free.** Handlers run in worker threads, so the server's event loop answers `GET /health` while a run proceeds (Requirement 5.4). anyio's default limit is 40 worker threads.
- **yapypl has no timeout:** the package holds no `fail_after`, `move_on_after` or timeout.

### F3. The OpenTelemetry SDK (Requirements 2.6, 3.2, 13.2)

- `opentelemetry.trace.set_tracer_provider` sets the global provider once per process; a second call logs "Overriding of current TracerProvider is not allowed" and changes nothing (`opentelemetry/trace/__init__.py`, lines 547 to 587).
- `opentelemetry.sdk.trace.SpanProcessor` has `on_start`, `on_end(span: ReadableSpan)`, `shutdown` and `force_flush`; `TracerProvider.add_span_processor` adds one to the provider's synchronous multi-processor, which calls `on_end` in the thread that ends the span. An exception in `on_end` reaches the code that ends the span, here yapypl's handler call, so the processor must never raise.
- `ReadableSpan` gives `attributes`, `status.status_code`, `start_time` and `end_time` in nanoseconds.
- The SDK is installed today only through FastAPI's extra `standard-no-fastapi-cloud-cli` (`uv.lock`, lines 363 to 376); the project does not name it (settled S2).

### F4. FastAPI's telemetry follows the global provider

`fastapi/telemetry/_asgi.py` (line 194) turns FastAPI's request spans on when the global tracer provider is configured. Once the server installs its provider, every HTTP request has a span; `RunStepSpanProcessor` passes them over, as they carry no `yapypl.handler.role`. No exporter is configured, so no span leaves the process.

### F5. The stream, a page that goes away, and a generator that yields (stage research, item 7)

- uvicorn `0.55.0` reports ASGI `spec_version` "2.3" (`uvicorn/protocols/http/h11_impl.py`, line 209, and the other protocols). For that version, Starlette `1.10.0`'s `StreamingResponse` listens for `http.disconnect` in a task group and cancels the response when the client goes (`starlette/responses.py`, lines 270 to 285).
- FastAPI `0.165.2` iterates an SSE endpoint's generator in a producer task of a task group that it enters on the request's exit stack, and cancels that task group when the response ends (`fastapi/routing.py`, lines 615 to 676). Its comment names PEP 789: a cancel scope must not stay open across a `yield` of an async generator. A generator suspended at a `yield` inside its own task group, when the producer is cancelled, is finalized later in another task, and the task group's exit then fails. So the pipeline execution opens no task group or cancel scope of its own across a `yield` (settled S3).
- FastAPI sends a keep-alive comment, `: ping`, every 15 seconds when the generator gives nothing (`fastapi/sse.py`, lines 236 to 241); the page's parser ignores comments.
- **What a run does when the page goes away:** the producer task is cancelled at the execution's `await` on its stage stream; the execution's `finally` stops observing and cancels the run's cancel scope. yapypl then starts no further handler call, but waits for the worker thread of the call in progress (F2): that step's model call runs to its end and is paid, with its retries (F6). Its call span then ends while no run is observed, so it reaches no stream, unless a new run has begun observing meanwhile, which then receives it (known limit L2).

### F6. Timeouts (stage research, item 6; Requirement 12.2)

- **OpenAI SDK `3.61.0`** (`openai/_constants.py`): `DEFAULT_TIMEOUT = Timeout(timeout=600, connect=5.0)`, `DEFAULT_MAX_RETRIES = 2`. The project creates `OpenAIClient()` with neither changed (`src/rag_advanced/query/main.py`, line 174; no other `timeout` or `max_retries` under `src/`). One call ends within about 3 × 600 seconds plus the back-off.
- **weaviate-client `4.25.1`** (`weaviate/config.py`, `Timeout`): `query` 30 seconds, `insert` 90, `init` 2. `WeaviateDatabase` calls `weaviate.connect_to_local` with no `additional_config`, so these hold.
- **yapypl:** none (F2).
- **Finding:** every external call of a run ends within its client's timeout, so a run cannot hang with no end. At the defaults a run makes three OpenAI calls (the query embedding, the reranking, the answering), each bounded by about 30 minutes in the worst case, and Weaviate searches bounded by 30 seconds. By Requirement 12.2, the server adds no timeout and no cancellation of its own, and no decision is brought. A very slow run keeps the running indicator up to that bound (known limit L3).

### F7. Two runs and the clients (OQ-3; Requirement 12.3)

- **Weaviate.** Its best practices page (`https://docs.weaviate.io/weaviate/best-practices#application-design-and-integration`): "Generally, the client object is thread-safe and can be used in parallel across multiple threads", with the limit "one batch import thread per client object". Its Python notes (`https://docs.weaviate.io/weaviate/client-libraries/python/notes-best-practices#thread-safety`): "While the Python client is fundamentally designed to be thread-safe … complete thread safety isn't guaranteed", and "The batching algorithm in our client is not thread-safe". A query run uses searches and counts only, no batch.
- **OpenAI.** The SDK's README (`openai-3.61.0.dist-info/METADATA`) says nothing on sharing a client between threads: unverified.
- Recorded and reported; overlapping runs stay out of scope (Requirement 12.3).

### F8. `fastapi dev`, a failed start and the port (stage research, item 5)

`fastapi dev` runs uvicorn with reload. With reload, uvicorn's supervisor binds the socket itself and passes it to a worker process (`uvicorn/main.py`, lines 636 to 640). When the app's startup fails, Starlette sends `lifespan.startup.failed` with the traceback's text (`starlette/routing.py`, lines 670 to 674), uvicorn logs it and "Application startup failed. Exiting." (`uvicorn/lifespan/on.py`, line 59), and the worker ends; `sys.exit(STARTUP_FAILURE)` applies only without reload (`uvicorn/main.py`, line 650). So after `doctor` passed, a failed opening of a resource leaves the supervisor running with the port bound, waiting for a change of the code (known limit L5). `doctor` runs before `fastapi dev` and never under the reloader, so its failures stop `make` before any port is bound.

### F9. `doctor` in the installed environment (Requirement 6.4)

`doctor` is a script of `[project.scripts]`, installed in `.venv/` by any sync. `uv run --no-sync doctor <kind>` runs it without syncing, as `make dev-backend` already runs `fastapi dev`, so the extra `server` stays installed. `doctor` exits with 1 on `not ready` (`src/rag_advanced/doctor/main.py`, line 68), and `make` stops at the first recipe line that fails, with its exit code 2.

### F10. The cost of one question, measured (Requirement 11.4; non-functional 1)

The results files of answer prompt 0.2.0 record the tokens of each model per run of 41 questions (`evals/results/v2/prompt-0.2.0/`). For `gpt-6-luna`, which reranks and answers (and rewrites when it is on), at the prices of `settings.toml` (USD 0.10 per 1M input tokens, 0.50 per 1M output tokens, reasoning included in output, checked on 2026-12-01):

| Run | Rewriting | Input tokens | Output tokens | Reasoning tokens | USD per run | USD per question |
| --- | --- | --- | --- | --- | --- | --- |
| `2026-12-04T16-21-29Z.json` | off | 175,492 | 23,440 | 13,711 | 0.0293 | 0.00071 |
| `2026-12-04T17-15-42Z.json` | off | 174,937 | 22,483 | 13,299 | 0.0287 | 0.00070 |
| `2026-12-04T18-13-14Z.json` | off | 202,481 | 23,013 | 13,430 | 0.0318 | 0.00078 |
| `2026-12-04T19-58-30Z.json` | on | 187,926 | 24,193 | 13,415 | 0.0309 | 0.00075 |

The embedding adds 630 tokens per run, under USD 0.0001. So one question cost about USD 0.0007 to 0.0008 in these runs, with about 170 reasoning tokens per call. The README's range, USD 0.0016 to 0.0046 per request at the defaults, assumes 1,000 to 4,000 reasoning tokens per `"medium"` call and stays the upper guide. The browser run names both (V11).

## Decisions

### Answered with the requirements

- **`shared-checks`:** not needed; `doctor` checks the project before the server starts; the command `query` and the eval do not change.
- **`live-checks`:** none; the browser run shows the server's start.
- **`pipeline-tracer`:** neither option; the trace is observed for the whole server; overlapping runs may mix their steps (OQ-3); `src/rag_advanced/query/main.py` does not change.
- Carried over: `docs-place` A (no new document) and `browser-check` A (the engineer's own browser).

### Settled in this design

The engineer may reopen any of these.

- **S1. The subject collection without a check (Requirement 6.3).** `create_query_pipeline` takes a `CheckedSubjectCollection`, which `SubjectPlanningProcessorHandler` needs for its subject count. `check_subject_collection` would check the collection again, which Requirement 6.3 forbids the server. So `open_query_resources` creates `CheckedSubjectCollection(subject_database=subject_database, subject_count=subject_database.count_subjects())`: one count, no check of existence, definition or content. `doctor subjects` has just checked that the collection exists and matches; that it holds subjects is not checked (known limit L4).
- **S2. `opentelemetry-sdk` named in the extra (Requirement 13.2).** The server imports `opentelemetry.sdk.trace` directly, so the extra `server` names it: `opentelemetry-sdk>=1.46.1`, the version `uv.lock` holds. `uv lock` adds the requirement and changes no version. `opentelemetry-api` comes through yapypl and is imported only for `trace` and `StatusCode`; it is named too, `opentelemetry-api>=1.46.1`, because the server imports it directly.
- **S3. A task group for the runs, owned by the lifespan (F5).** The lifespan opens one anyio task group for the server's life; each run's pipeline runs in it, inside a cancel scope of its own. The execution's generator holds no task group or cancel scope across a `yield`; its `finally` only calls `cancel()` on the run's scope. Hidden dependency: anyio's structured concurrency. Benefit: a page that goes away cannot leave a cancel scope to be closed in another task (PEP 789, named by FastAPI's own code), and stopping the server cancels the runs in progress.
- **S4. The hand-off from the worker thread.** `on_end` calls `anyio.from_thread.run_sync(stage_sender.send_nowait, stage_event, token=event_loop_token)`, with the token the run takes from `anyio.lowlevel.current_token()` (anyio 4.11 and later). It works from any thread and blocks the worker thread until the event loop has taken the event, so the steps arrive in the order the spans end. A failed hand-off (the stream closed, the loop gone) is logged and never raised (F3).
- **S5. What an overlap does (Requirement 3.4).** The run that begins observing last takes every step until its stream ends; the earlier run then reports no more steps and still sends its answer; steps that end after both have ended reach no stream. A test pins this behaviour.
- **S6. No failed run in the browser run.** A live failure would need Weaviate stopped (a Docker command) or a costly run; the error event path is covered by the server's tests, and the page's handling of it was accepted in UI stage 5.
- **S7. No integration test.** The one real run is the browser run of Requirement 17.2.
- **S8. The test of UI stage 5 `test_server_main_answers_without_an_openai_key` is removed.** The real server needs the key now; that the tests need none is shown by `make test-backend` with `OPENAI_API_KEY` empty (V4).

## The files

### `pyproject.toml` (changed; S2)

```toml
[project.optional-dependencies]
server = [
    "fastapi[standard-no-fastapi-cloud-cli]>=0.165.2",
    "opentelemetry-api>=1.46.1",
    "opentelemetry-sdk>=1.46.1",
]
```

### `uv.lock` (changed by `uv lock` only)

The extra `server` of the project's package lists the two packages; no version changes.

### `Makefile` (changed; Requirements 6, 14.4)

Head comment:

```make
#   make dev-backend     run doctor chunks and doctor subjects, then, when both are ready, start the
#                        server at http://127.0.0.1:9300 with the real pipeline, reloading on a change
```

Recipe:

```make
dev-backend: backend-installed
	uv run --no-sync doctor chunks
	uv run --no-sync doctor subjects
	uv run --no-sync fastapi dev --host $(BACKEND_HOST) --port $(BACKEND_PORT)
```

The comment above the server's block adds: "dev-backend starts the server only when doctor chunks and doctor subjects are ready; the server makes no start checks of its own."

### `src/rag_advanced/server/query/query_resources.py` (new)

```python
"""The costly resources of the server's query runs, opened once when the server starts.

open_query_resources loads the key with load_secrets, as the command query does, opens the chunk and the subject
collections and the OpenAI client, creates the strategies with create_query_strategies, and counts the subjects for
the planner. It checks no collection: make dev-backend runs doctor first. Read by server/main.py.
"""

@dataclass(frozen=True)
class QueryResources:
    """What every run of the server uses: the five strategies and the subject collection with its count."""
    query_strategies: QueryStrategies
    checked_subject_collection: CheckedSubjectCollection


@contextmanager
def open_query_resources(settings: Settings) -> Iterator[QueryResources]:
    """Open the resources once; close them in reverse order when the server stops, also after an error."""
    load_secrets(settings.base_dir)
    with (
        ChunkDatabase(settings.weaviate) as chunk_database,
        SubjectDatabase(settings.weaviate) as subject_database,
        OpenAIClient() as openai_client,
    ):
        yield QueryResources(
            query_strategies=create_query_strategies(settings, openai_client, chunk_database),
            checked_subject_collection=CheckedSubjectCollection(
                subject_database=subject_database, subject_count=subject_database.count_subjects()
            ),
        )
```

Imports: `from openai import OpenAI as OpenAIClient` (the root `CLAUDE.md`, "Library names"), `ChunkDatabase`, `SubjectDatabase`, `CheckedSubjectCollection`, `QueryStrategies`, `create_query_strategies`, `Settings`, `load_secrets`.

### `src/rag_advanced/server/query/run_step_span_processor.py` (new)

```python
"""RunStepSpanProcessor: the steps of the observed run, from the processor call spans of yapypl's trace.

The server installs it once, when it starts, on the global tracer provider, which the pipelines of
create_query_pipeline use. It serves one run at a time: a step that ends while a run is observed goes to that run's
stage stream; two overlapping runs may mix their steps (docs/UI_BRIEF.md, OQ-3); a step that ends while no run is
observed goes nowhere. Read by PipelineQueryExecution and server/main.py.
"""

# yapypl's published span attributes (its README, "Tracing").
_HANDLER_ROLE_ATTRIBUTE = "yapypl.handler.role"
_HANDLER_NAME_ATTRIBUTE = "yapypl.handler.name"
_PROCESSOR_ROLE = "processor"
_NANOSECONDS_PER_MILLISECOND = 1_000_000


@dataclass(frozen=True)
class _ObservedRun:
    stage_sender: MemoryObjectSendStream[StageEvent]
    event_loop_token: EventLoopToken


class RunStepSpanProcessor(SpanProcessor):
    """Passes each processor call span that ends without an error to the observed run, as a stage event."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._observed_run: _ObservedRun | None = None

    @contextmanager
    def observing(
        self, stage_sender: MemoryObjectSendStream[StageEvent], event_loop_token: EventLoopToken
    ) -> Iterator[None]:
        """Observe one run until the block ends; a later observing() takes over (S5)."""
        observed_run = _ObservedRun(stage_sender, event_loop_token)
        with self._lock:
            self._observed_run = observed_run
        try:
            yield
        finally:
            with self._lock:
                if self._observed_run is observed_run:
                    self._observed_run = None

    def on_end(self, span: ReadableSpan) -> None:
        stage_event = stage_event_of(span)
        if stage_event is None:
            return
        with self._lock:
            observed_run = self._observed_run
        if observed_run is None:
            return
        try:
            from_thread.run_sync(
                observed_run.stage_sender.send_nowait, stage_event, token=observed_run.event_loop_token
            )
        except Exception:  # an exception here would fail the handler call (F3)
            _logger.warning("The step %s reached no run", stage_event.name, exc_info=True)


def stage_event_of(span: ReadableSpan) -> StageEvent | None:
    """The stage event of a processor call span that ended without an error; None for any other span."""
    attributes = span.attributes or {}
    if attributes.get(_HANDLER_ROLE_ATTRIBUTE) != _PROCESSOR_ROLE or span.status.status_code is StatusCode.ERROR:
        return None
    if span.start_time is None or span.end_time is None:
        return None
    duration_ms = round((span.end_time - span.start_time) / _NANOSECONDS_PER_MILLISECOND)
    return StageEvent(name=str(attributes[_HANDLER_NAME_ATTRIBUTE]), duration_ms=duration_ms)


def install_run_step_span_processor() -> RunStepSpanProcessor:
    """Return the one processor of the process, installing it on a new global TracerProvider the first time.
    Raise RuntimeError when another provider is already the global one, so the server would see no step."""
```

`install_run_step_span_processor` keeps the processor in a module-level variable: the global tracer provider is set once per process (F3), so the processor is too, and a second start in the same process, such as the tests', takes the same one. `on_start`, `shutdown` and `force_flush` keep the SDK's defaults.

### `src/rag_advanced/server/query/pipeline_query_execution.py` (new)

```python
"""PipelineQueryExecution: one run of the query pipeline for a checked request, behind QueryExecution.

It builds the pipeline with the query application's functions, as the command query does, runs it in the server's
task group, and yields the start, a stage for each step as RunStepSpanProcessor reports it, and the cited answer.
It sends no note. A failed run raises the pipeline's error after the last step it reported. Read by server/main.py
and query/router.py.
"""


class PipelineQueryExecution(QueryExecution):
    def __init__(
        self,
        settings: Settings,
        query_resources: QueryResources,
        run_step_span_processor: RunStepSpanProcessor,
        run_task_group: TaskGroup,
    ) -> None: ...

    async def run(self, query_request: QueryRequest) -> AsyncIterator[QueryRunEvent]:
        yield StartEvent(question=query_request.question, access_level=query_request.access_level)
        pipeline = create_query_pipeline(
            self._settings,
            QuestionFeederHandler((create_question_message(query_request, self._settings),)),
            CitedAnswerCollectorHandler(),
            self._query_resources.query_strategies,
            self._query_resources.checked_subject_collection,
        )
        stage_sender, stage_receiver = create_memory_object_stream[StageEvent](math.inf)
        run_outcome = _RunOutcome()
        run_scope = CancelScope()
        with self._run_step_span_processor.observing(stage_sender, current_token()):
            self._run_task_group.start_soon(_run_pipeline, pipeline, stage_sender, run_outcome, run_scope)
            try:
                async with stage_receiver:
                    async for stage_event in stage_receiver:
                        yield stage_event
            finally:
                run_scope.cancel()
        cited_answer = run_outcome.cited_answer()  # raises the run's error
        yield AnswerEvent(text=cited_answer.answer, sources=list(cited_answer.citations.sources))


async def _run_pipeline(pipeline, stage_sender, run_outcome, run_scope) -> None:
    """Run the pipeline in its cancel scope; keep its result or its error; close the stage stream at its end.
    No exception leaves it, so a failed run never cancels the server's task group."""
    async with stage_sender:
        with run_scope:
            try:
                run_outcome.cited_answers = await pipeline.run()
            except Exception as error:
                run_outcome.error = error
```

`_RunOutcome` is a private helper of this module: the cited answers or the error, and `cited_answer()`, which raises the error, or a `RuntimeError` when the run ended without either (a cancelled run). Each step is handed off before yapypl passes the handler's result on (F2, S4), so every stage event is in the stream before `_run_pipeline` closes it.

### `src/rag_advanced/server/main.py` (changed)

```python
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
```

The head comment says the lifespan reads `settings.toml`, installs the span processor, opens the query resources and the task group of the runs once, and closes them when the server stops; that `make dev-backend` runs `doctor` first and the server makes no start checks of its own; and that the server serves one chat at a time (OQ-3). `GET /health` does not change.

### `src/rag_advanced/server/query/router.py` (changed)

`query_execution(request: Request) -> QueryExecution` returns `request.app.state.query_execution`. The import of `SampleQueryExecution` goes; `checked_query_request`, `_schema_refusal_line`, `stream_query` and `RUN_FAILED_MESSAGE` do not change. The head comment drops its sentence on UI stage 6.

### `src/rag_advanced/server/query/query_execution.py` (changed)

The class docstring drops "In UI stage 5 the execution is the sample run. In UI stage 6 …" and says the server's execution is `PipelineQueryExecution`; `run`'s docstring reads "Yield the run's events in order: the start, each stage as it ends, the answer." The interface does not change.

### `src/rag_advanced/server/query/schemas.py` (changed, the docstring only; Requirement 8.1)

"A stream sends start, then note, then one stage per step in the pipeline's order, then answer" becomes "A stream sends start, then a note when the run gives one, then one stage per step as it ends, then answer". The table's `note` line reads "a line about the run, shown below its start; a run may send none". No model changes.

### `src/rag_advanced/server/query/sample_query_execution.py` (deleted)

### `tests/server/conftest.py` (new)

The server's test doubles and fixtures, so no test opens a resource:

- the doubles of the strategies: `StubQueryRewritingStrategy` (the question as its one search query), `StubQueryEmbeddingStrategy` (a fixed vector), `StubRetrievalStrategy` (three chunks of `handbook/severance.md` and `handbook/making-a-career.md`; it records the groups of each `chunk_filter`), `StubRerankingStrategy` (the ids of the first `top_k` candidates), `StubAnsweringStrategy` (a fixed text that cites `[handbook/severance.md]`, then `[handbook/making-a-career.md]`, then `[nowhere.md]`), `FailingRerankingStrategy` (raises `RuntimeError("the index at /srv/secret/index is broken")`), `SleepingAnsweringStrategy` (sleeps a given time first), `BlockingAnsweringStrategy` (waits for a `threading.Event`);
- `StubSubjectDatabase`: `count_subjects()` gives 9, `search_by_vector` two subjects;
- `StubQueryResourcesOpener`: called with the settings, a context manager that yields `QueryResources` of the doubles the test set, and counts `opened` and `closed`;
- the autouse fixture `query_resources_opener`, which puts the opener in place of `rag_advanced.server.main.open_query_resources` with `monkeypatch` and removes `OPENAI_API_KEY` from the environment;
- the fixture `client`: `TestClient(app)` in a `with` block, `app.dependency_overrides` reset after it.

### `tests/server/test_server_main.py` (changed)

`client` comes from the conftest; the sample's wait goes. Kept: `test_server_main_health_returns_ok`, `test_server_main_openapi_documents_both_endpoints_and_the_schemas`, `test_server_main_docs_returns_swagger_ui`. Removed: `test_server_main_answers_without_an_openai_key` (S8). New: `test_server_main_opens_the_query_resources_once_per_start` (three requests, `opened` 1; after the `with` block, `closed` 1).

### `tests/server/query/test_query_router.py` (changed)

`STAGES`, `SAMPLE_TYPES` and the sample's assertions go. The expected step names of the default pipeline are written in the tests only (Requirement 2.5): `query-embedding`, `subject-planning`, `retrieval`, `reranking`, `answering`, `citation`.

- `test_query_router_streams_the_pipeline_run_for_each_access_level`: start, six stages in that order, answer; no note; the answer's text is the stub's, its sources `["handbook/severance.md", "handbook/making-a-career.md"]`.
- `test_query_router_refuses_a_request_before_any_event`: unchanged.
- `test_query_router_ends_a_failed_run_with_an_error_event` and `test_query_router_sends_only_the_error_when_the_run_fails_before_its_start`: unchanged, with their executions behind `dependency_overrides`.
- `test_query_router_ends_a_run_whose_step_fails_with_an_error_event`: with `FailingRerankingStrategy`, the stream is start, the stages of the query embedding, the subject planning and the retrieval, then the error event; neither "secret" nor "Traceback" is in it; `caplog` holds the exception; the next request, with the stub reranker, ends with its answer.
- `test_query_router_answers_requests_in_a_row_independently`: each stream holds its own start, six stages and answer.
- `test_query_router_delivers_each_stage_as_it_ends_through_a_running_server`: the live server of UI stage 5 with `SleepingAnsweringStrategy(0.5)`; the `answering` stage arrives at least 0.45 seconds after the `reranking` stage, with its `duration_ms` at least 450.
- `test_query_router_answers_health_while_a_run_proceeds`: the live server with `BlockingAnsweringStrategy`; while the run waits, `GET /health` answers 200 within 2 seconds; the event is set, and the stream ends with its answer.

### `tests/server/query/test_pipeline_query_execution.py` (new)

Each test runs `PipelineQueryExecution` inside `anyio.run` with a task group of its own, the installed processor and `QueryResources` of the doubles.

- `test_pipeline_query_execution_yields_the_start_the_steps_and_the_answer`
- `test_pipeline_query_execution_shows_the_rewriting_step_when_rewriting_is_on`: settings from `apply_parameters(load_settings(), "query", {"rewriting": True})`; seven stages, `query-rewriting` first (Done when 6).
- `test_pipeline_query_execution_reads_only_the_groups_of_the_access_level`: `employee` gives the groups `all`; `manager` gives `all` and `manager`, as `[access]` names them.
- `test_pipeline_query_execution_measures_the_duration_of_a_slow_step`: `SleepingAnsweringStrategy(0.2)` gives `answering` at least 200 ms.
- `test_pipeline_query_execution_raises_the_error_of_a_failed_step_after_its_steps`
- `test_pipeline_query_execution_keeps_the_steps_of_runs_in_a_row_apart`

### `tests/server/query/test_run_step_span_processor.py` (new)

The processor on a provider of the test's own, `TracerProvider()` with the processor added, passed to a small pipeline of yapypl's public API, `Pipeline("test", tracer_provider=provider)`, with a feeder of two messages, two processors and a collector written in the test.

- `test_run_step_span_processor_reports_each_processor_call_as_it_ends`
- `test_run_step_span_processor_passes_over_feeder_and_collector_calls`
- `test_run_step_span_processor_passes_over_a_failed_processor_call`
- `test_run_step_span_processor_reports_nothing_while_no_run_is_observed`
- `test_run_step_span_processor_gives_the_steps_to_the_run_that_began_observing_last` (S5)
- `test_run_step_span_processor_install_returns_the_one_processor_of_the_global_provider`

### `tests/server/query/test_query_resources.py` (new)

`ChunkDatabase`, `SubjectDatabase`, `OpenAIClient`, `create_query_strategies` and `load_secrets` replaced in the module `rag_advanced.server.query.query_resources` by recording doubles.

- `test_query_resources_opens_each_resource_once_and_closes_them_in_reverse_order`
- `test_query_resources_counts_the_subjects_and_checks_no_collection` (S1: no call of `check_collection`)
- `test_query_resources_closes_what_it_opened_when_an_opening_fails`

### `tests/server/query/test_sample_query_execution.py` (deleted)

### `src/ui/src/runtime/query-runtime-provider.tsx` (changed, the head comment only)

Lines 10 and 11, "In UI stage 6 the query pipeline takes the sample run's place behind QueryExecution, and the events and the page do not change.", are removed. No other line of `src/ui/` changes.

### `README.md` (changed)

- Line 78: the server "needs the optional extra `server` of `pyproject.toml`, Weaviate running with its filled chunk and subject collections, and the OpenAI key in `.env`".
- The row of `make dev-backend`: "Check the project with `doctor chunks` and `doctor subjects`, then, when both are ready, start the server at `http://127.0.0.1:9300` with the real pipeline, reloading on a change of its code, with Swagger UI at `http://127.0.0.1:9300/docs`; it stops when a check of `doctor` fails, the port is taken or the extra is missing".
- Line 110 becomes the way to run the page with real answers, in order: Weaviate with both collections filled (`make setup`, then the ingest of both collections above); `.env` with the key; `make backend-setup`; `make dev-backend` in one terminal; `make dev` in another; `http://127.0.0.1:5173`. Then: "Each question asked in the page is a real run that calls OpenAI and costs money, as one request of `uv run query`: about USD 0.0016 to 0.0046 at the defaults, at the assumptions and prices above; the runs of the eval with answer prompt 0.2.0 measured about USD 0.0007 to 0.0008 per question, at about 170 reasoning tokens per call. The page serves one chat at a time: two questions that run at once, from two tabs, may mix their steps."

### `docs/PROJECT_MAP.md` (changed)

- The tree: `server/query/` loses `sample_query_execution.py` and gains `query_resources.py`, `run_step_span_processor.py` and `pipeline_query_execution.py`.
- The rows of `Makefile` (`dev-backend` runs `doctor chunks` and `doctor subjects` first), `pyproject.toml` (the extra names FastAPI, `opentelemetry-api` and `opentelemetry-sdk`), `src/ui/` ("the chat on the server's runs of the query pipeline …", no sample), `src/rag_advanced/server/` (each new module, no sample run, no "No model, no Weaviate, no `.env`", no sentence on UI stage 6; one chat at a time) and `tests/` (`tests/server/conftest.py` with the doubles; no test opens a resource).

## Known limits

The final report lists each (Requirement 17.3).

- **L1. Overlapping runs** may mix their steps (S5; OQ-3).
- **L2. A page that goes away** leaves its step in progress to finish and be paid, at most one model call with its retries; later steps do not run. That step reaches the next run's stream if the next run began meanwhile (F5).
- **L3. A slow run** keeps the running indicator up to the clients' timeouts, about 30 minutes per OpenAI call in the worst case (F6).
- **L4. An empty collection** passes `doctor`. With no chunk, a run finds no candidate and the pipeline answers from nothing. With no subject, the planner searches with a limit of 0; what Weaviate answers to it is not checked, and the run may fail with the error event.
- **L5. A failed opening after `doctor` passed**, such as Weaviate stopped between `doctor` and the start, or before a reload of `fastapi dev`, prints uvicorn's "Application startup failed" with a traceback; the reloader keeps the port bound and waits for a change of the code (F8).
- **L6. Stopping the server** waits for the handler call in progress of each run.
- **L7. FastAPI's request spans** are recorded, then dropped, once the global provider is installed (F4).
- **L8. Two runs and the clients:** Weaviate's documentation calls its client generally thread-safe but not guaranteed; the OpenAI SDK's README says nothing (F7).

## The order of the build

1. Record the start: the commit, `git status`, the SHA-256 of the stage document and of `docs/UI_BRIEF.md`, the count of `uv run pytest`.
2. `pyproject.toml`, then `uv lock`, then `make backend-setup`.
3. `run_step_span_processor.py` with its tests.
4. `query_resources.py` with its tests.
5. `pipeline_query_execution.py` with its tests.
6. `main.py`, `router.py`, the docstrings of `query_execution.py` and `schemas.py`; the deletion of the sample execution and its test; `tests/server/conftest.py`; the changed tests of the router and of the app.
7. The `Makefile`.
8. The head comment of the runtime module, `README.md`, `docs/PROJECT_MAP.md`.
9. The checks without a browser (V1 to V10).
10. The browser run (V11), on the engineer's word.

`uv run pytest` syncs the environment without the extra and so removes it (UI stage 5, F8); the build runs it at the start and at the end, and runs `make backend-setup` again after it before any check of the server.

## Verification plan

| | Check | Shows |
| --- | --- | --- |
| V1 | `uv run pytest` before and after; the counts equal | Requirements 10.2, 16.4; Done when 13 |
| V2 | `git diff uv.lock` shows the extra's two requirements and no version change | Requirement 13 |
| V3 | `make test-backend` | Requirements 2 to 9, 11.1, 11.2 |
| V4 | `make test-backend` with `OPENAI_API_KEY=` set empty in that command's environment; its exit code and count quoted | Done when 12 |
| V5 | `make build` exits with 0 | Done when 14 |
| V6 | `make -n dev-backend` prints `doctor chunks` and `doctor subjects` before `fastapi dev`, each a recipe line of its own | Done when 2 |
| V7 | `grep -rnE "['\"](query-rewriting\|query-embedding\|subject-planning\|retrieval\|reranking\|answering\|citation)['\"]"` over `src/rag_advanced/server/` and `src/ui/src/` finds nothing; `grep -rn "duration_ms="` over `src/rag_advanced/server/` finds only `stage_event_of` | Done when 5 |
| V8 | `grep -rnE "check_collection\|check_subject_collection\|count_chunks\|DatabaseUnavailableError\|doctor"` over `src/rag_advanced/server/` finds no check; `grep -rnE "SampleQueryExecution\|SAMPLE_RUN\|Demonstration"` over `src/` and `tests/` finds nothing | Requirements 6.3, 9; Done when 2, 17 |
| V9 | `git diff --stat` against the starting commit: only the change set of Requirement 16.1; the diff of `src/ui/` the head comment only, of `schemas.py` its docstring only; nothing under `src/rag_advanced/` outside `server/`, under `tests/` outside `server/`, under `evals/` | Requirements 8, 10, 16; Done when 11, 13 |
| V10 | the SHA-256 of the stage document and of `docs/UI_BRIEF.md` equal to those of the start; the untracked files of the start unchanged | Requirement 16.5, 16.6 |
| V11 | the browser run | Done when 1, 3, 4, 8, 15 |

### The browser run (V11)

The build starts `make dev-backend` in the background and quotes its console up to the server's start: both reports of `doctor` ending in `ready`, then uvicorn's "Application startup complete". It checks `lsof -nP -iTCP:9300 -sTCP:LISTEN` (`127.0.0.1:9300` only) and `curl -i http://127.0.0.1:9300/health`, then starts `make dev`. If `doctor` says `not ready`, the build stops, quotes the report, and runs nothing to fix it.

It then names the cost and asks the engineer for their word: one question, one time, about USD 0.0007 to 0.0008 as measured in the eval runs of answer prompt 0.2.0 (F10), at most about USD 0.0046 at the README's assumptions of 1,000 to 4,000 reasoning tokens per call, at the prices of `settings.toml` checked on 2026-12-01; nothing keeps spending after the run.

The checklist for the engineer, in one tab:

1. The start line shows the access level and the question.
2. The steps arrive one by one, each with its duration, and no note line.
3. The end line, then the answer with its inline citations and the sources list below it.
4. During the run, `http://127.0.0.1:9300/health` in another tab answers `{"status":"ok"}`.
5. The browser's console shows no error.

The report records the engineer's answer per line and the console of `make dev-backend` for the run.

## Error handling: where the build stops

- A test that fails, `make build` that fails, or `uv lock` that changes a version: the build stops and reports.
- `doctor` not ready before the browser run: the build stops and reports what `doctor` says; it runs no Docker command and no ingest.
- A finding that a run can hang with no end, or anything that needs a file outside the change set: the build stops and brings it to the engineer.
- The browser run: only on the engineer's word, after the cost is named.

## Cost

- The build: no model call in V1 to V10. The start of `make dev-backend` opens the Weaviate connections and creates the OpenAI client, and makes no model call.
- The browser run: one question, about USD 0.0007 to 0.0008 as measured (F10), at most about USD 0.0046 at the README's assumptions, at the prices of `settings.toml` checked on 2026-12-01; one time; nothing keeps spending after the run ends.
- Packages: `opentelemetry-api` and `opentelemetry-sdk` from PyPI, at no charge, already in `uv.lock`.
