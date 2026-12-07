# Requirements: UI stage 6, Real answers

## Introduction

[`docs/ui-stages/ui-stage-6-real-answers.md`](../../../docs/ui-stages/ui-stage-6-real-answers.md), "Objective": "Put the real query pipeline behind `QueryExecution`, so that each question is answered by the pipeline and the Stage Log shows the steps that the run actually executed, with their measured durations. The HTTP/SSE contract and the page's presentation of a run stay as UI Stage 5 left them."

The stage document is the one source of these requirements ([`.kiro/steering/specs-from-stages.md`](../../steering/specs-from-stages.md), rule 2). [`docs/UI_BRIEF.md`](../../../docs/UI_BRIEF.md) is background: section 4.2 (the server as one more entry point of the query pipeline), section 4.3 (where the server lives), section 5, item 6 ("The server runs the query pipeline once per question; the stream carries a `stage` event as each step ends, with its name and time, from yapypl's spans, and the real `answer`. Checked with model calls on the engineer's word."), section 6 ("No model call without the engineer's word") and section 10, OQ-3 (two questions at the same time).

The previous stage is accepted (rule 5): UI stage 5 is commit `b4b91a8`; commit `fd5952d` records its acceptance; `docs/UI_BRIEF.md`, section 9, says "UI stage 5 is done; UI stage 6 is next." The stage document was added in commit `b6ad5a7`. The engineer then changed it, and `docs/UI_BRIEF.md`, uncommitted:

- the principle "Each layer keeps its owner", section 4 ("Server resources") and "Done when" item 2: `make dev-backend` first runs the command `doctor` for the chunk and the subject collections; the server starts only when every check passes, and makes no start checks of its own;
- section 2, the research, "Out of Scope" and "Done when" item 7: the runs are taken to come from one chat, one at a time; two runs that overlap may mix their steps, a known limit, not solved in this stage; the research no longer asks how the events of two questions are kept apart;
- `docs/UI_BRIEF.md`, OQ-3: "From UI stage 6 the steps of two overlapping runs may also mix in their streams, since the trace is observed for the whole server; keeping them apart is an architectural question left open. A known limit while the page serves one chat."

These requirements follow the changed documents.

The stage asks for research. Its findings, with their sources and every version, are in `design.md`; these requirements name no version.

### What the repository holds today

Read on 2026-12-07, at commit `b6ad5a7`, with the engineer's changes of the stage document and of `docs/UI_BRIEF.md` in the working tree:

- **The server.** `src/rag_advanced/server/main.py`: the lifespan reads `settings.toml` with `load_settings()`, checks `[access]` with `check_access_settings` and keeps the settings in `app.state.settings`; it reads no `.env`, opens no Weaviate connection and creates no OpenAI client. `GET /health` answers `{"status": "ok"}`.
- **The router.** `src/rag_advanced/server/query/router.py`: the dependency `query_execution()` returns `SampleQueryExecution()`; `checked_query_request` checks the body with `QueryRequestBody`, then with `check_query_request` and `[access]`, and refuses with 422 and `{"detail": "<line>"}`; `stream_query` writes each event the execution yields, and turns an exception into `ErrorEvent(message="The run failed on the server.")`, with the exception logged by `_logger.exception` to the server's console.
- **The boundary.** `src/rag_advanced/server/query/query_execution.py`: `QueryExecution.run(query_request)` yields the run's events and raises when the run fails. Its docstring, and those of the router and of the sample execution, say that in UI stage 6 the query pipeline takes the sample run's place.
- **The contract.** `src/rag_advanced/server/query/schemas.py` owns it: `QueryRequestBody` (`question`, `access_level`, no other field), `QueryRefusal`, and the events `start` (`question`, `access_level`), `note` (`text`), `stage` (`name`, `duration_ms`, a whole number), `answer` (`text`, `sources`) and `error` (`message`), named by their field `type`. Its docstring says: "A stream sends start, then note, then one stage per step in the pipeline's order, then answer."
- **The sample run.** `src/rag_advanced/server/query/sample_query_execution.py` holds `SAMPLE_RUN` (the note "Demonstration run: …", six steps with fixed names and durations, the answer's body and two sources), `SampleQueryExecution`, `demonstration_line` and `literal_markdown`.
- **The server's tests.** `tests/server/test_server_main.py`, among them `test_server_main_answers_without_an_openai_key`; `tests/server/query/test_query_router.py`, which puts other executions behind the boundary with `app.dependency_overrides[query_execution]` (`FailingQueryExecution`, `FailingBeforeStartQueryExecution`) and serves the app with Uvicorn on a free loopback port to time the stages; `tests/server/query/test_sample_query_execution.py`.
- **The command `doctor`.** `src/rag_advanced/doctor/main.py`: `doctor chunks` and `doctor subjects` each check, in order, the settings, the secrets (with `load_secrets`), Weaviate over REST and over gRPC, and the production collection of their kind, which must exist and match its definition. A check whose dependency failed is skipped. It prints one line per check, then `ready` or `not ready`, and exits with 0 or 1. It does not check that a collection holds chunks or subjects: `make setup` runs `make doctor`, `uv run doctor chunks`, on the freshly created, empty chunk collection. Its tests are in `tests/doctor/test_doctor_main.py`.
- **The command `query`.** `main()` of `src/rag_advanced/query/main.py` (lines 125 to 192) checks the settings, the request, the run parameters, the secrets, Weaviate, the chunk collection (that it exists, matches and holds chunks) and the subject collection with `check_subject_collection` (that it exists, matches and holds subjects; it returns the `CheckedSubjectCollection` that `create_query_pipeline` takes). It then opens `OpenAIClient()`, creates the strategies with `create_query_strategies`, the first message with `create_question_message`, the pipeline with `create_query_pipeline`, `QuestionFeederHandler((question_message,))` and `CitedAnswerCollectorHandler()`, and runs it with `anyio.run(pipeline.run)`. `evals/main.py` imports `check_subject_collection`, `create_query_pipeline` and `create_query_strategies`.
- **The pipeline.** `create_query_pipeline` creates `Pipeline("query")` with no tracer provider, so its spans go to the global tracer provider, and adds `QueryRewritingProcessorHandler` only when `rewriting` of `[query.defaults]` is on (off in `settings.toml`), then the query embedding, the subject planning, the retrieval, the reranking, the answering and the citation. The handlers give yapypl the names `query-rewriting`, `query-embedding`, `subject-planning`, `retrieval`, `reranking`, `answering` and `citation`.
- **The citations.** `CitationProcessorHandler` sets `citations.sources` to the cited names that are sources of kept chunks, in the order of their first citation, and `citations.unknown` to the rest.
- **yapypl's tracing,** from its README (the package's `METADATA`, section "Tracing"): each message of the feeder gets its own trace; each handler call has a call span, named `<handler role> <handler name>`, with the attributes `yapypl.handler.role` (`feeder`, `processor`, `splitter` or `collector`), `yapypl.handler.name`, `yapypl.handler.method` and others; a call span measures the handler call, excluding the time spent waiting to receive or send a message; call spans are current in the handler's worker thread; a pipeline uses the global tracer provider when `run()` starts, unless the application passes `Pipeline(..., tracer_provider=provider)`. "The application owns tracing configuration": yapypl configures no provider. yapypl depends on `opentelemetry-api` only. `opentelemetry-sdk` is in `uv.lock` only through FastAPI's extra `standard-no-fastapi-cloud-cli`, that is, through the project's extra `server`.
- **The page.** It takes no second question while one runs. `src/ui/src/runtime/stage-log-state.ts` keeps a run's note as `null` when the run gives none, and `src/ui/src/components/stage-log.tsx` draws no note line then. The head comment of `src/ui/src/runtime/query-runtime-provider.tsx` (lines 10 and 11) says that in UI stage 6 the query pipeline takes the sample run's place.
- **The `Makefile`.** `make dev-backend` runs `uv run --no-sync fastapi dev --host 127.0.0.1 --port 9300` after the check `backend-installed`. `--no-sync` matters: a `uv run` that syncs removes the extra `server`.
- **`README.md`.** "Development" says the server needs "in this stage no Weaviate and no key", and, below the table, "In this stage the server plays a sample run and calls no model."
- **The cost of one request,** `README.md`, "Development": "about USD 0.0016 to 0.0046 at the defaults", with rewriting off and vector search, assuming chunks of about 250 words at 1.3 tokens per word, 1,000 to 4,000 reasoning tokens per reranking and answering call, and the prices of `settings.toml`, checked on 2026-12-01. The same section says that with answer prompt 0.2.0 the answers are longer.
- **Files outside this stage.** The working tree holds untracked files: a `STOP` file in eight homework spec folders (`stage-1`, `stage-4`, `stage-6` to `stage-11`) and in the folders of UI stages 2, 3 and 4, and `.kiro/specs/store-in-each-chunk-the/`.

### Decisions

1. **`shared-checks`: where the server takes the start checks and their words.** **Answered by the engineer: not needed.** The stage document now has `make dev-backend` run the command `doctor` first, and the server makes no start checks of its own. The command `query` and the eval do not change.
2. **`live-checks`: who makes the checks that need the local Weaviate and the key.** **Answered by the engineer: none.** The browser run shows the server start (Requirement 17.2); "Done when" item 2 is checked without a live run (Requirement 17.1).
3. **`pipeline-tracer`: how a run's trace reaches only that run.** **Answered by the engineer: neither.** The stage document now takes the runs to come from one chat, one at a time; overlapping runs may mix their steps, a known limit (`docs/UI_BRIEF.md`, OQ-3), not solved in this stage. `src/rag_advanced/query/main.py` does not change. By OQ-3, the trace is observed for the whole server.

Two answers of earlier UI stages are carried over as the reading of this stage; the engineer may reopen either:

- **Documentation** (UI stage 3, decision `docs-place`, answer A): no new document. The places are described in `docs/PROJECT_MAP.md`, the modules begin with a comment that says what they own, the contract stays documented in the server's schemas module, and `README.md`, "Development", gains the way to run the page with real answers (Requirement 15).
- **The browser check** (UI stage 3, decision `browser-check`, answer A): the build first passes every check that needs no browser; then it starts `make dev-backend` and `make dev`, and the engineer opens `http://127.0.0.1:5173` in their own browser and goes through a checklist. In this stage the checklist holds the one real run of "Done when" item 15, on the engineer's word, with its cost named first, and the server's start before it (Requirement 17.2).

### How the stage is read

- **"Each processor of the pipeline that completes."** A step is one call span whose handler role is `processor` and which ends without an error. A processor call that fails is not a step: the run then fails (Requirement 7). Feeder, splitter and collector calls, the collector's `finish()` included, are not steps.
- **"In the order the processors complete."** The stage events follow the order in which the call spans end. The server does not sort them and does not assume the pipeline's order.
- **"Its name, as its handler gives it to yapypl."** The step's name is the handler's name as the trace records it.
- **"Its duration, as the trace measures the handler call."** The duration is the call span's measured time, sent as `duration_ms`, a whole number of milliseconds, as the contract has it; the design names the rounding.
- **"The runs are taken to come from one chat, one at a time."** The server observes the trace once, for the whole server, through the global tracer provider, which yapypl's pipelines use when the application gives none, as `create_query_pipeline` gives none. A step that ends while a run proceeds goes to that run's stream. The server does nothing to keep two overlapping runs apart: it neither refuses, nor queues, nor tells their steps apart. The page sends one question at a time; two browser tabs, or a run the page left whose handler calls still finish, can overlap.
- **"No demonstration note."** The pipeline execution sends no note event. The note event stays in the contract, and the page draws no note line for a run that gives none, as it does today. The contract's documentation changes only to say that a run may give no note; no event, field or type changes.
- **"The pipeline's answer text as the model wrote it."** The answer event carries the answer of the run's cited answer, with no first line added and nothing changed. Its sources are the run's cited sources, `citations.sources`: the cited sources of kept chunks, in the order of first citation. Unknown citations are not sent (out of scope).
- **"With the settings of `settings.toml`."** Every run uses `settings.toml` as it is; a request carries no run parameter, because the request schema, unchanged, takes only `question` and `access_level`. The run reads only the groups of the request's access level, as `check_query_request` returns them.
- **"Costly resources"** are the OpenAI client, the Weaviate connections of the chunk and subject collections, and what the server creates from them once, such as the strategies; the design lists them. Each request gets its own pipeline, with a feeder that holds its one question and a collector.
- **"`make dev-backend` first checks the project with the command `doctor`, for the chunk and the subject collections."** It runs `doctor chunks` and `doctor subjects`, each on the production collection of its kind, unchanged, and starts the server only when both end with `ready`. Otherwise `make dev-backend` ends with an exit code other than 0, after `doctor`'s report, and nothing listens on `127.0.0.1:9300`.
- **"The server makes no start checks of its own."** The server checks neither the secrets, nor Weaviate, nor a collection, and holds no text of `doctor` or of the command `query`. What it needs to run, it takes as the command `query` takes it: it loads the key with `load_secrets`, because the OpenAI client needs it, and keeps reading `settings.toml` and checking `[access]` with `check_access_settings`, as in UI stage 5, because the request check needs them.
- **An empty collection.** `doctor` passes a collection that holds no chunk or no subject, as it must after `make setup` and before the first ingest; the command `query` refuses one. The server adds no check for it. What a run, or the server's start, then does is named by the design and reported as a known limit.
- **The doctor runs once per `make dev-backend`.** `fastapi dev` restarts the server on a change of its code without running `doctor` again. What the server does when a resource cannot be opened at such a restart, such as Weaviate stopped meanwhile, is named by the design and reported as a known limit.
- **"The exception, with its details, goes to the server's console only."** A run that fails after its start may write its traceback to the console.
- **"The command `query` and the evaluation keep working as before."** The command `doctor`, the command `query` and the eval keep their output, their exit codes and their tests. Nothing under `src/rag_advanced/` outside `server/` changes, and `evals/` does not change. The build makes no real run of `query` or of the eval.
- **The research.** Its findings decide one thing: whether a run can hang with no end; on that finding the design brings a decision to the engineer, and until then the server sets no timeout and cancels nothing of its own. Its finding on OQ-3, whether two runs may share the clients, is recorded and reported; overlapping runs stay out of scope whatever it finds.

### Left to the design

These are design questions; where one needs the engineer, the design brings it as a decision:

- the research the stage lists, with its sources and versions: how the command `query` builds and runs the pipeline and what of it the server shares; how a run's trace is observed through yapypl's documented interface while the run proceeds; how the handlers run and whether the server answers other requests during a run; which resources are costly and how they are opened at start and closed at stop; the timeouts of the OpenAI SDK, the Weaviate client and yapypl; what happens to a run when the page goes away; whether two runs may share the OpenAI and Weaviate clients;
- the observation of the trace for the whole server: the global tracer provider set when the server starts, how a step reaches the stream of the run in progress, and what an overlap of two runs does;
- how the server's tests live with the one global tracer provider that OpenTelemetry lets a process set;
- how the server gets the checked subject collection that `create_query_pipeline` takes, while it makes no start check of its own;
- how `make dev-backend` runs `doctor` in the installed environment, so that no sync removes the extra `server`;
- what the server does when opening a resource fails at its start after `doctor` passed, and with an empty collection;
- whether `opentelemetry-sdk`, or any other package the server imports directly, is declared in the extra `server`;
- the name and the module of the pipeline execution, by the root `CLAUDE.md`, "Names";
- how the server's tests put test doubles in place of the strategies or the resources;
- the rounding of `duration_ms`;
- the search that shows no step name, order or duration written in the server or the page;
- whether the browser run also shows a failed run for "Done when" item 10, and if so how, with its cost.

### Scope

In scope:

- the pipeline execution behind `QueryExecution`, the observation of the trace, and the server's resources and lifespan in `src/rag_advanced/server/`;
- the removal of `SampleQueryExecution` and its sample data;
- `make dev-backend`, which runs `doctor` first, and the `Makefile`'s head comment;
- the server's tests in `tests/server/`;
- `pyproject.toml` and `uv.lock`, only for a package the design names;
- the docstring of the contract in `schemas.py`, for the optional note;
- the head comment of `src/ui/src/runtime/query-runtime-provider.tsx`;
- `README.md` and `docs/PROJECT_MAP.md`;
- the checks: `make test-backend`, `uv run pytest`, `make build`, `make -n dev-backend`, and the browser run, with the server's start before it.

Out of scope:

- everything in the stage's "Out of Scope": what each step took and gave, and rows that open; the final screenshot and README; request parameters other than the question and the access level; unknown citations in the page; a timeout or cancellation of our own, unless the research shows that a run can hang with no end; overlapping runs: keeping their steps apart, and sharing the clients between them (OQ-3); LLM token streaming; persistent conversation or stage log storage; authentication and authorization; production deployment;
- start checks of the server's own;
- any change of the commands `doctor` and `query` or of the eval: every file under `src/rag_advanced/` outside `server/`, and `evals/`;
- any change of behaviour in the page: every file under `src/ui/` apart from the one head comment;
- every existing test outside `tests/server/`, and any new test outside it; `settings.toml`;
- `docs/UI_BRIEF.md`, `docs/HOMEWORK_BRIEF.md` and the stage documents: a mismatch is reported, not edited;
- any live check outside the browser run (decision `live-checks`); any command against Docker;
- any commit or push; any model call without the engineer's word; any read or change of `.env` by the build itself.

## Glossary

- **Stage document**: `docs/ui-stages/ui-stage-6-real-answers.md`, with the engineer's uncommitted changes.
- **Server**: the FastAPI application in `src/rag_advanced/server/`, at `http://127.0.0.1:9300`.
- **Contract**: the request, the refusal and the events that `src/rag_advanced/server/query/schemas.py` defines (UI stage 5, Requirement 4).
- **Request**: one submitted question with its access level, checked by `QueryRequestBody` and `check_query_request`.
- **Run**: what one accepted request starts on the server: its events, from the start to the answer or the error.
- **Run in progress**: a run that has started and has not sent its terminal event.
- **Overlapping runs**: two runs in progress at the same time.
- **Pipeline execution**: the query execution of this stage, behind `QueryExecution`, which runs the query pipeline once for one request and reports the run.
- **Trace**: the spans yapypl records for the one message of a run.
- **Call span**: the span of one handler call in a trace, with the handler's role and name, and the measured time of the call.
- **Trace observation**: what the server sets once, at its start, on the global tracer provider, and which receives the call spans of every run.
- **Step**: a call span of a processor that ends without an error, reported as one stage event with its name and duration.
- **Server resources**: what the server opens once when it starts and closes when it stops: the OpenAI client, the Weaviate connections, and what it creates from them once.
- **Doctor checks**: the checks of `doctor chunks` and `doctor subjects`: the settings, the secrets, Weaviate over REST and over gRPC, and the production collection of the kind, which must exist and match its definition.
- **Real run**: a run that calls OpenAI; it costs money.
- **Test double**: an object of a test that stands in for a strategy or a resource, named by the root `CLAUDE.md`, "Names" (`Stub<Kind>`, `<Behaviour><Kind>`).
- **Ordinary Python tests**: `uv run pytest`, which leaves out the markers `integration` and `weaviate` and does not import the server's tests.
- **Change set**: every file the build adds, changes or deletes against the commit it starts from, which it records, apart from `.venv/`, `src/ui/node_modules/` and `src/ui/dist/`.

## Requirement 1: The pipeline execution

**User story:** As a visitor, I want my question answered by the real query pipeline at my access level, so that the page gives the answer the command `query` would give.

#### Acceptance criteria

1. THE server SHALL pass each accepted request to the pipeline execution, behind `QueryExecution`, with no change to the router's handling of the request and the events.
2. WHEN a request is accepted, THE pipeline execution SHALL start exactly one run of the query pipeline, with that request's question and access level, and SHALL first yield the start event with the question and the access level as the server received them.
3. THE pipeline execution SHALL build each run with the query application's functions: the first message with `create_question_message`, the pipeline with `create_query_pipeline`, a `QuestionFeederHandler` that holds the request's one question, and the strategies of `create_query_strategies`. IT SHALL NOT build a pipeline, a handler list or a strategy of its own.
4. EACH run SHALL use the settings of `settings.toml` as they are, and SHALL read only the groups of the request's access level, as `check_query_request` returns them.
5. THE pipeline execution SHALL call these functions as they are, as the command `query` and the eval call them; `src/rag_advanced/query/main.py` SHALL NOT change.

## Requirement 2: Steps from the trace

**User story:** As a visitor, I want the stage log to show the steps the pipeline really ran, as each ends, with the time it took, so that I see how my question was answered.

#### Acceptance criteria

1. WHEN a call span ends whose handler role is `processor` and which ends without an error, THE pipeline execution of the run in progress SHALL yield one stage event for it, before the next step ends: its name, the handler's name as the trace records it; its duration, the call span's measured time, in whole milliseconds by the rounding the design names.
2. THE stage events SHALL follow the order in which the call spans end.
3. A call of a feeder, a splitter or a collector, the collector's `finish()` included, and a processor call that fails, SHALL NOT be reported as a step.
4. THE steps shown SHALL follow the pipeline that ran. A pipeline with another set of processors, such as the one with `rewriting` on, SHALL be shown with no change to the server or the page.
5. No step name, no order of steps and no duration SHALL be written in the server or the page; the tests may state the expected values to pin them.
6. THE trace SHALL be observed only through yapypl's documented tracing interface: its call spans, their attributes and the global tracer provider its pipelines use. No private module of yapypl SHALL be imported.

## Requirement 3: One chat, one run at a time

**User story:** As a visitor in one chat, I want my question's stream to carry the steps of its own run, so that the stage log shows what my question ran.

#### Acceptance criteria

1. THE runs SHALL be taken to come from one chat, one at a time, as the page sends them.
2. THE server SHALL set the trace observation once, when it starts, on the global tracer provider. WHEN a step ends while one run is in progress, THE step SHALL reach that run's stream.
3. WHEN runs follow each other, EACH stream SHALL hold the steps of its own run only: no step lost, none twice, none of an earlier run.
4. IF two runs overlap, such as questions from two browser tabs, THEN their steps MAY mix: a known limit (`docs/UI_BRIEF.md`, OQ-3), not solved in this stage. THE server SHALL add nothing to keep overlapping runs apart. THE design SHALL name what an overlap does, and the build SHALL report it.
5. A step that ends while no run is in progress SHALL reach no stream.

## Requirement 4: The answer

**User story:** As a visitor, I want the pipeline's own answer, with its citations and the sources it cited, so that I can check each fact against its file.

#### Acceptance criteria

1. WHEN the run succeeds, THE pipeline execution SHALL yield the answer event as its last event, after the stage event of the last step.
2. THE answer event's text SHALL be the answer of the run's cited answer as the model wrote it, with its inline citations; nothing SHALL be added to it or changed in it.
3. THE answer event's sources SHALL be the run's cited sources, `citations.sources`, in their order, the order of first citation. Unknown citations SHALL NOT be sent.
4. THE run SHALL send no note event, and the answer SHALL have no demonstration line.

## Requirement 5: Server resources

**User story:** As the engineer, I want the costly resources opened once when the server starts, so that a question does not pay for connections and the server keeps answering while a run proceeds.

#### Acceptance criteria

1. WHEN the server starts, IT SHALL open the server resources once: the OpenAI client, the Weaviate connections, and what it creates from them once, as the design lists them.
2. WHEN the server stops, IT SHALL close every resource it opened.
3. A run SHALL open no connection and create no client of its own; it SHALL use the server resources.
4. WHILE a run proceeds, THE server SHALL answer `GET /health`.
5. `GET /health` SHALL keep its answer of UI stage 5, and SHALL call no model and run no query.

## Requirement 6: The start through `doctor`

**User story:** As the engineer, I want `make dev-backend` to check the project with `doctor` before the server starts, so that a server that cannot run the pipeline never starts, and I read what to run in the words I already know.

#### Acceptance criteria

1. `make dev-backend` SHALL first run the command `doctor` for the chunk collection and for the subject collection, `doctor chunks` and `doctor subjects`, each on the production collection of its kind, and SHALL start the server only when both end with `ready`.
2. IF a doctor check fails, THEN `make dev-backend` SHALL stop with an exit code other than 0, after `doctor`'s report, and the server SHALL NOT start: nothing SHALL listen on `127.0.0.1:9300`.
3. THE server SHALL make no start check of its own: it SHALL check neither the secrets, nor Weaviate, nor a collection, and SHALL hold no text, hint or line of what to run of `doctor` or of the command `query`. IT SHALL keep reading `settings.toml` and checking `[access]` with `check_access_settings`, as in UI stage 5, and SHALL load the key with `load_secrets`, as the command `query` does.
4. `make dev-backend` SHALL run `doctor` in the environment that `make backend-setup` installed, with no sync that removes the extra `server`.
5. THE command `doctor` SHALL NOT change.

## Requirement 7: Failed runs

**User story:** As a visitor, I want a run that fails to end with an error and let me ask again, so that the page never hangs on a failure; as the engineer, I want the details in the console only.

#### Acceptance criteria

1. IF a run fails after its start, a step's exception or a pipeline failure, THEN the stream SHALL end with the error event of UI stage 5, whose message SHALL stay "The run failed on the server.", and the server SHALL end the response.
2. THE exception, with its details, SHALL go to the server's console only. No traceback, exception text, file path, setting value or secret SHALL reach the page.
3. AFTER a failed run, THE server resources and the trace observation SHALL stay usable, and the next request SHALL run.
4. THE page SHALL need no change to show a failed run: the chat shows the error and the stage log closes the run with "Run N failed", as UI stage 5, Requirement 8, has it.

## Requirement 8: The contract and the page

**User story:** As the engineer, I want the real runs to reach the page through the boundary of UI stage 5, so that the page and the stream stay as they were accepted.

#### Acceptance criteria

1. THE contract SHALL NOT change: the endpoint, the request schema, the refusal, the events, their fields and types, the terminal events and the error message. ITS documentation in `schemas.py` SHALL change only to say that a run may send no note.
2. THE router SHALL keep checking the request before any event and writing what the execution yields; IT SHALL change only to take the pipeline execution and the server resources in the sample execution's place.
3. No file of the page SHALL change, apart from the head comment of `src/ui/src/runtime/query-runtime-provider.tsx`, which SHALL no longer name the sample run or UI stage 6.
4. A successful run SHALL look in the page as in UI stage 5: its start line, one row per step with its duration, its end line, the answer whole after the last step with its sources list, apart from the steps, durations and answer that the pipeline now gives, and with no note line. UI stage 5, Requirements 7, 8 and 9, SHALL still hold.

## Requirement 9: The sample execution

**User story:** As the engineer, I want the sample run gone, so that the server has one way to answer and nothing in it pretends to be a run.

#### Acceptance criteria

1. `SampleQueryExecution`, `SAMPLE_RUN`, `demonstration_line`, `literal_markdown` and their module SHALL be removed, together with `tests/server/query/test_sample_query_execution.py`.
2. THE server SHALL answer with the pipeline execution only.
3. THE server's tests SHALL use test doubles of their own for the runs they check.
4. No module of the server and no test SHALL hold the note, the step names, the durations, the answer or the sources of the sample run.

## Requirement 10: The commands `doctor` and `query`, and the eval

**User story:** As the engineer, I want the commands `doctor` and `query` and the eval to work as before, so that the page is one more way to ask the same pipeline.

#### Acceptance criteria

1. THE commands `doctor` and `query` and the eval SHALL keep their output, their exit codes and their behaviour.
2. EVERY existing test outside `tests/server/` SHALL pass unchanged; none SHALL be changed or removed.
3. No test SHALL be added outside `tests/server/`.
4. No file under `src/rag_advanced/` outside `server/`, and no file under `evals/`, SHALL change.

## Requirement 11: Model calls, cost and tests

**User story:** As the engineer, I want every real run to happen only on my word, with its cost named first, so that the build never spends money I did not approve.

#### Acceptance criteria

1. THE server's tests SHALL make no model call, and SHALL pass with no OpenAI key, no `.env` read and no running Weaviate: they SHALL run the pipeline execution with test doubles of its strategies or of its resources.
2. `make test-backend` SHALL run them; `uv run pytest` SHALL keep leaving them out.
3. A test that calls the real API, if the design adds one, SHALL carry the marker `integration`, and SHALL run only on the engineer's word.
4. ANY check of the build that makes a real run, in the terminal or in the browser, SHALL first name its cost and its conditions, from `README.md`, "Development", rechecked by the design, and SHALL run only on the engineer's word.
5. THE build SHALL make no other real run, and SHALL run neither the command `query` nor the eval against OpenAI.
6. THE build SHALL make no live check of its own (decision `live-checks`). IT SHALL start `make dev-backend` only for the browser run of Requirement 17.2; that start runs `doctor` and opens the server resources, and makes no model call.

## Requirement 12: Research findings

**User story:** As the engineer, I want the stage's research answered with sources, so that each choice of the design rests on what the libraries really do.

#### Acceptance criteria

1. THE design SHALL answer each question of the stage's "Research", with its source and the version it holds for.
2. IF the research shows that a run can hang with no end, THEN THE design SHALL bring a timeout or a cancellation to the engineer as a decision. OTHERWISE THE server SHALL add no timeout and no cancellation of its own.
3. THE design SHALL record whether the OpenAI and the Weaviate clients may be used by two runs at the same time (OQ-3), and the build SHALL report it. Whatever it finds, overlapping runs SHALL stay out of scope.
4. THE design SHALL say what happens to a run, and to what it costs, when the page goes away while the run proceeds, and whether its later steps can reach the stream of the next run; the build SHALL report it as a known limit.

## Requirement 13: Dependencies

**User story:** As the engineer, I want any new package named, pinned and kept in the extra `server`, so that the commands and the eval install as before.

#### Acceptance criteria

1. `dependencies` of `pyproject.toml` SHALL NOT change.
2. A package the server imports directly SHALL come through the extra `server`; the design SHALL name each new entry with the requirement it serves. `uv.lock` SHALL be written by uv only.
3. No npm package SHALL be added, removed or changed.
4. No dependency SHALL come from Kiro Crew, the Crew App SDK, the Crew Gateway or crew-sdk-chat-lab, and none SHALL point to a path outside the repository.

## Requirement 14: Development commands

**User story:** As the engineer, I want the commands of UI stage 5 to keep working, so that I run the page with real answers the way I ran it with the sample.

#### Acceptance criteria

1. `make backend-setup`, `make dev-backend`, `make test-backend`, `make ui-setup`, `make dev` and `make build` SHALL keep their purpose, their addresses and their stops of UI stage 5.
2. `make dev-backend` SHALL start the server at `http://127.0.0.1:9300` with the real pipeline, reloading on a change of its code, after `doctor` as Requirement 6 says.
3. AFTER `make test-backend`, `make build` and the runs of `make dev-backend` and `make dev`, `git status` SHALL show no generated file outside the change set of Requirement 16.1.
4. THE `Makefile`'s head comment SHALL say that `make dev-backend` runs `doctor chunks` and `doctor subjects` first and starts the server only when both are ready.

## Requirement 15: Documentation

**User story:** As the engineer, or an agent new to the project, I want the way to run the page with real answers written down, so that UI stage 7 starts from it without reading this spec.

#### Acceptance criteria

1. `README.md`, "Development", SHALL say how to run the page with real answers, in the order they are needed: Weaviate running with its filled chunk and subject collections; the OpenAI key in `.env`; the extra `server` with `make backend-setup`; the server with `make dev-backend`, which runs `doctor` for both collections first and starts the server only when both are ready; the page with `make dev`. IT SHALL say that every question asked in the page is a real run that calls OpenAI and costs money, with the cost of one request and its conditions, and SHALL no longer say that the server plays a sample run or needs no Weaviate and no key.
2. `docs/PROJECT_MAP.md` SHALL show the actual structure: the pipeline execution, the trace observation and every other new module, no sample execution, the changed tests, and the rows of the `Makefile`, `src/rag_advanced/server/` and `tests/` that describe them.
3. EACH new or changed module of the server SHALL begin with a comment that says what it owns and who reads it. THE comment of the module that holds the trace observation SHALL say that it serves one run at a time and that overlapping runs may mix their steps (OQ-3). No comment SHALL name the sample run, and none SHALL name a file, function or module that a later stage changes.
4. No new document SHALL be added.
5. `docs/UI_BRIEF.md`, `docs/HOMEWORK_BRIEF.md` and the stage documents SHALL NOT change in the build. A mismatch the build finds in them SHALL be reported with its line and a proposed wording, such as section 4.2 ("the Weaviate connections with the collection checks" opened by the server; "One question, one trace … so the events of one question reach only its own stream"), section 4.3 (`sample_query_execution.py`) and section 9 ("UI stage 6 is next").

## Requirement 16: The change set

**User story:** As the engineer, I want this stage to change the server, its start, its tests and the documents only, so that the RAG, its commands, its eval and the page work as before.

#### Acceptance criteria

1. THE change set SHALL be: the new, changed and deleted files under `src/rag_advanced/server/` and `tests/server/`; `pyproject.toml` and `uv.lock`, only under Requirement 13.2; the `Makefile`; `src/ui/src/runtime/query-runtime-provider.tsx`, its head comment only; `README.md`; `docs/PROJECT_MAP.md`; and this spec's own files. THE stage document and `docs/UI_BRIEF.md`, changed by the engineer before the build, SHALL be listed apart.
2. No other file SHALL change; among them: `settings.toml`, every file under `src/rag_advanced/` outside `server/`, every other file under `src/ui/`, `tests/` outside `server/`, `evals/`, `scripts/`, `data/`, `devenv/`, `.agents/`, `.claude/`, `.kiro/steering/`, every `CLAUDE.md`, `docs/UI_BRIEF.md`, `docs/HOMEWORK_BRIEF.md`, `docs/ENGINEERING_CASE_STUDY.md`, the stage documents and the specs of the homework and of UI stages 1 to 5.
3. THE build SHALL make no commit or push; SHALL neither read, print, copy nor change `.env`; SHALL run no Docker command; and SHALL install packages only into the project's `.venv/`.
4. `uv run pytest` SHALL pass with the same count of passed tests as before the build; the build SHALL record both counts.
5. THE files that were untracked before the build ("Files outside this stage") SHALL stay as they are, and the check of the change set SHALL list them apart.
6. WHILE the engineer's changes of the stage document and of `docs/UI_BRIEF.md` are uncommitted, THE build SHALL record the SHA-256 of each when it starts and SHALL confirm at its end that both are unchanged.

## Requirement 17: Acceptance

**User story:** As the engineer, I want each item of the stage's "Done when" checked, so that I can accept the stage and start UI stage 7.

#### Acceptance criteria

1. EACH item of the stage's "Done when" SHALL be met by the requirements and checked as follows. The checks marked "browser" are made in the browser run of 17.2.

   | Done when | Requirements | Check |
   | --- | --- | --- |
   | 1. With Weaviate, filled collections and the key, `make dev-backend` starts the server with the real pipeline | 5.1, 6.1, 14.2 | browser: before the question, the build starts `make dev-backend` and quotes its console, both reports of `doctor` ending in `ready` and the server's start, `lsof` showing `127.0.0.1:9300` only, and `curl` of `/health` |
   | 2. When a check of `doctor` fails, `make dev-backend` stops with what `doctor` says, and the server does not start | 6 | `make -n dev-backend` shows `doctor chunks` and `doctor subjects` as recipe lines before the server's start, so `make` stops at the first that exits with 1; the existing tests of `doctor` pin its report and its exit code on `not ready`; a search of the server's package finds no check of the secrets, Weaviate or a collection |
   | 3. A question is answered by the real pipeline, with its citations and cited sources | 1, 4 | the server's tests with test doubles of the strategies: the answer event carries the cited answer's text and `citations.sources`; browser: item 15 |
   | 4. The stage log shows the steps that ran, one by one as they end, with measured durations, and no note | 2.1 to 2.3, 4.4 | the server's tests: one stage per processor call, from the trace, with a duration measured from a test double that takes a known time; the live-server test: each stage arrives as its step ends; browser: item 15 |
   | 5. No step name, order or duration is written in the server or the page | 2.5, 8.3 | the search the design names, over `src/rag_advanced/server/` and `src/ui/src/`, finds nothing; the diff of `src/ui/` shows the head comment only |
   | 6. A pipeline with another set of processors is shown with no change, as a test shows | 2.4 | the server's test with `rewriting` on reports the rewriting step too |
   | 7. Overlapping runs, whose steps may mix, are reported as a known limit | 3, 15.3, 17.3 | the server's test of two runs in a row: each stream holds only its own steps; the head comment of 15.3 quoted; the final report names the limit, what an overlap does and its cause |
   | 8. The server answers `GET /health` while a run proceeds | 5.4 | the live-server test: `/health` answers while a test double holds a run; browser: `/health` answers during the real run |
   | 9. Costly resources are opened once per server start | 5.1 to 5.3 | the server's test counts the openings across a start and several runs, and the closings at the stop |
   | 10. A failed run ends with the error event; the chat shows the error, the log "Run N failed"; the details stay in the console | 7 | the server's tests of a failing step: the error event, the exception in the console, nothing of it in the stream, then a run that succeeds; the page unchanged since its acceptance in UI stage 5; a failed run in the browser run only as the design brings it |
   | 11. The HTTP/SSE contract and the page's presentation of a successful run are unchanged | 8 | the diff of `schemas.py` shows its docstring only; the diff of `src/ui/` the head comment only; the contract tests of UI stage 5 kept |
   | 12. `make test-backend` passes with no key, no running Weaviate and no model call | 11.1, 11.2 | its exit code and count quoted, run with `OPENAI_API_KEY` empty; the design names how it shows that no Weaviate connection is opened |
   | 13. The regression tests pass; `query` and the eval work as before | 10 | `uv run pytest` before and after, the counts equal; the diff shows nothing under `src/rag_advanced/` outside `server/`, under `tests/` outside `server/`, or under `evals/` |
   | 14. TypeScript verification and `make build` succeed | 8.3 | `make build` exits with 0 |
   | 15. One real run in the browser, on the engineer's word with its cost named, shows a real answer and its steps | 11.4, 17.2 | browser |
   | 16. The way to run the page with real answers is documented | 14.4, 15 | the lines of `README.md`, the `Makefile`'s head comment and the rows of `docs/PROJECT_MAP.md` quoted |
   | 17. `SampleQueryExecution` and its sample data are removed | 9 | the module and its test deleted; a search of `src/` and `tests/` for `SampleQueryExecution`, `SAMPLE_RUN` and "Demonstration" finds nothing |

2. THE browser run SHALL be made by the engineer in their own browser (carried over from UI stage 3, decision `browser-check`, answer A). THE build SHALL first pass every check of 17.1 that needs no browser; THEN it SHALL start `make dev-backend` against the local Weaviate and `.env`, quote its console up to the server's start, check `lsof` and `/health` as row 1 says, start `make dev`, name the cost of one question with its conditions, and stop and ask the engineer to ask one question in one tab and go through a checklist the tasks give: the start line, the steps arriving one by one with their durations, no note, the end line, the answer with its inline citations and the sources list, `GET /health` answering during the run, and a console with no error. THE report SHALL record the engineer's answer for each line, and SHALL NOT claim a check the engineer did not report. THE build SHALL use no browser of its own.
3. THE final report SHALL follow "Required report" of the Implementation Agent Rules, SHALL give the full path of every file written, changed or removed, and SHALL list every problem outside this stage that the build finds, among them the known limits of overlapping runs (Requirement 3.4), of the empty collection, of a restart of `fastapi dev` and of Requirement 12.4, the finding of Requirement 12.3, and the mismatches of Requirement 15.5, without fixing them.

## Non-functional requirements

1. **Cost.** The build's tests, `make -n dev-backend` and the start of `make dev-backend` make no model call. Each question asked in the page is a real run: about USD 0.0016 to 0.0046 per question at the defaults of `settings.toml` (rewriting off, vector search), assuming chunks of about 250 words at 1.3 tokens per word, 1,000 to 4,000 reasoning tokens per reranking and answering call, and the prices of `settings.toml` checked on 2026-12-01 (`README.md`, "Development"). Answer prompt 0.2.0 writes longer answers, so the design rechecks the figure before it is named for the browser run. The cost is per question, one time, and nothing keeps spending after the run ends.
2. **One owner per concept.** The pipeline and its strategies in the query application's functions; the readiness of the project in the command `doctor`; the contract in the server's schemas; the steps in the trace, observed once for the server; the runs, their numbers and their lines in the page's stage log state; the places in `docs/PROJECT_MAP.md`.
3. **Security.** Both servers listen on loopback only; no CORS; the server reads `.env` through `load_secrets` only, as the command `query` does; nothing of a traceback, a file path, a setting or a secret reaches the page; an employee's request reads only the groups of `employee`.
4. **Responsiveness.** The server answers `GET /health` while a run proceeds, and each step reaches the page when it ends, not when the run ends.
5. **Local only.** The page requests nothing outside its own origin; the server calls only OpenAI and the local Weaviate.
6. **Style.** The new and changed texts are in English, in the plain style of the existing documents: short sentences, names in backticks.
