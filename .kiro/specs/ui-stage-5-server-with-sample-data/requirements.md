# Requirements: UI stage 5, Server with sample data

## Introduction

[`docs/ui-stages/ui-stage-5-server-with-sample-data.md`](../../../docs/ui-stages/ui-stage-5-server-with-sample-data.md), "Objective": "Introduce a working FastAPI server that reproduces the sample query run established in UI Stage 4. Replace the browser-side stand-in with an HTTP/SSE integration. Preserve the accepted chat and Stage Log behavior while making the server the authoritative source of query execution reports and answers. The complete interaction must work without executing the real RAG pipeline."

The stage document is the one source of these requirements ([`.kiro/steering/specs-from-stages.md`](../../steering/specs-from-stages.md), rule 2). [`docs/UI_BRIEF.md`](../../../docs/UI_BRIEF.md) is background: section 4.2 (the stream), section 4.3 (where the server lives), section 4.4 (the stack), section 5, item 5 ("The FastAPI server: `GET /health`, and `POST /api/query`, which streams the sample run of stage 4 from its fixtures as SSE; the stand-in is removed; `make dev-backend`, `make test-backend`. No model call."), and section 10, OQ-2, which this stage resolves.

The previous stage is accepted (rule 5): UI stage 4 is commit `baa0f3a`; commit `d9bffc9` records its acceptance in [`.kiro/specs/ui-stage-4-stage-log-on-a-stand-in/tasks.md`](../ui-stage-4-stage-log-on-a-stand-in/tasks.md); `docs/UI_BRIEF.md`, section 9, says "UI stage 4 is done; UI stage 5 is next."

The stage asks for research findings, requirements, a technical design, implementation tasks and a verification plan. The research findings, with every version, and the verification plan are in `design.md`; these requirements name no version.

### What the repository holds today

Read on 2026-12-07, at commit `a977245`:

- **The stand-in.** `src/ui/src/query/query-stand-in.ts` exports `answerQuery(request, runReportListener): Promise<QueryAnswer>`. It reports the start with the request's access level and question, the note, then each step after a wait as long as its sample duration, then the end, and returns the answer. `SAMPLE_RUN` (lines 14 to 41) holds the note "Demonstration run: the steps and their durations are a sample; no pipeline ran.", the six steps with their durations (`query-embedding` 400 ms, `subject-planning` 300 ms, `retrieval` 500 ms, `reranking` 900 ms, `answering` 1400 ms, `citation` 300 ms: 3.8 seconds in all), the answer's fixed body in Markdown and its sources, `handbook/severance.md` and `handbook/making-a-career.md`. `demonstrationLine` (lines 61 to 66) writes the answer's first line: "**Demonstration answer:** the stand-in in the browser wrote it; no RAG pipeline ran. Access level: `<level>`. Question: <question>", the question with its line breaks as spaces and every ASCII punctuation mark escaped (`literalMarkdown`, lines 68 to 71).
- **The contract.** `src/ui/src/query/query-contract.ts` holds the access levels (`employee`, `manager`), the default (`employee`), `QueryRequest`, `QueryAnswer`, `QueryStep` (`name`, `durationMs`), `QueryRunReport` (`start` with the access level and the question, `note`, `step`, `end`) and `QueryRunReportListener`. It has no report of a failure.
- **The runtime.** `src/ui/src/runtime/query-runtime-provider.tsx` creates assistant-ui's `LocalRuntime` with a `ChatModelAdapter` whose `run` passes the newest question and the access level of its run configuration to `answerQuery`, with the stage log's `dispatch` as the listener, and returns the answer as one message: the text part, then one document source part per source. It is the one module that imports the stand-in.
- **The stage log.** `src/ui/src/runtime/stage-log-state.ts` holds the runs of the page in the provider's `useReducer`: a start opens the next run, numbered by the count of starts since the page opened; a note, a step or an end goes to the last run; at most 500 lines, the oldest runs dropped whole. `src/ui/src/components/stage-log.tsx` draws each run: the start line "Run N · <access level> · <question>", the note, one row per step with its duration ("0.4 s"), and "Run N ended" once the run has ended. A run that never ends shows no end line.
- **The chat's error presentation.** The Thread, `src/ui/src/components/assistant-ui/elements/thread.aui.tsx`, draws assistant-ui's `MessagePrimitive.Error` with `ErrorPrimitive.Message` below an assistant message (lines 217 to 225, used at line 283). No run has shown it yet: the stand-in never fails.
- **`vite.config.ts`** serves the page on `127.0.0.1:5173`, `strictPort: true`; it has no proxy.
- **The request check of the query application.** `check_query_request(request, access_settings)` in `src/rag_advanced/query/query_pipeline/shared/query_request.py` (lines 74 to 99) refuses, at the first problem: a request that is not an object, or lacks `question` or `access_level`, or names an access level that is not a key of `[access]` in `settings.toml`, with `AccessDeniedError` ("access denied: …"); a field other than `question`, `access_level`, `id`, `updated` and `parameters`, or a `question` that is not a text with a character other than white space, with `InvalidRequestError` ("invalid request: …"). Both are `RequestRefusedError`, whose text is the whole line to show; the command `query` prints it and exits with 1. `[access]` of `settings.toml` (lines 159 to 161) holds `employee` and `manager`.
- **The settings.** `load_settings()` in `src/rag_advanced/settings.py` reads `settings.toml` only; `load_secrets()` is a separate call that reads `.env`.
- **The Python project.** `pyproject.toml` has no optional extra and no FastAPI; its `[project.scripts]` are `migrate`, `doctor`, `ingest` and `query`; pytest leaves out the markers `integration` and `weaviate` (`addopts`). Every package under `src/rag_advanced/` has an `__init__.py`; `tests/` has none. There is no `src/rag_advanced/server/` and no `tests/server/`.
- **The `Makefile`** has `setup` (whose `bootstrap` step runs `uv sync`), `doctor`, `weaviate-down`, `ui-setup`, `dev` and `build`. Its comment says: "Only ui-setup installs packages; dev and build stop when they are missing."
- **`README.md`**, "Development", lists `make ui-setup`, `make dev` and `make build` among the commands; it names no server.
- **`docs/PROJECT_MAP.md`** shows the stand-in in `src/ui/src/query/` and `docs/ui-stages/` with the documents of UI stages 1 to 4; the stage 5 document, added in commit `a977245`, is not in the tree.
- **Files outside this stage.** The working tree holds untracked files: a `STOP` file in eight homework spec folders (`stage-1`, `stage-4`, `stage-6` to `stage-11`) and in the folders of UI stages 2, 3 and 4, and `.kiro/specs/store-in-each-chunk-the/`.
- **Python tests.** UI stage 4 recorded `709 passed, 32 deselected` for `uv run pytest` on 2026-12-07; the build records its own count before it changes anything.

### Decisions

The stage asks to present unresolved decisions to the engineer. Four change these requirements; the fourth comes from the engineer's rule on failures. The engineer answered all four; the requirements below follow the answers.

1. **`request-check`: how the server checks a request.** The stage asks to "preserve the existing semantics of question and access-level validation for the supported request fields". Options:
   - **A (recommended):** the server's schema takes `question` and `access_level`, both texts, and no other field; the server then passes the request to the query application's check, `check_query_request`, unchanged, with `[access]` of `settings.toml`, and refuses what it refuses, with its line ("access denied: …", "invalid request: …"). The access levels and the rule of the question keep one owner. The server reads `settings.toml` when it starts; that reads no `.env` and needs no secret (Requirement 3).
   - **B:** the server's schema alone checks the values: `access_level` one of `employee` and `manager`, `question` a text that is not blank. The server reads no settings, but the access levels and the rule of the question get a second copy beside `[access]` and `check_query_request`.

   **Answered A by the engineer.**
2. **`failed-run-line`: how the stage log closes a run that failed after it started.** The stage says such a run "must not remain indefinitely open or be presented as successfully completed", and asks the design to bring any presentation change for failures to the engineer. Options:
   - **A:** a failure line in the place of the end line, with the run's number and what happened, such as "Run 3 failed: the stream ended before the answer"; the same words stand in the chat's error.
   - **B (recommended):** a failure line in the place of the end line, with the run's number only, "Run 3 failed", as the end line has the number only (UI stage 4, decision `end-line`, answer B). What happened is said once, in the chat's error.

   **Answered B by the engineer.**
3. **`backend-install`: how the optional extra `server` is installed.** The stage asks to "preserve the existing explicit dependency installation approach" and to introduce `make dev-backend` and `make test-backend`. Options:
   - **A (recommended):** one explicit command, `uv sync --extra server`, written in `README.md`. `make dev-backend` and `make test-backend` install nothing: when FastAPI is missing they stop with a message that names that command, as `make dev` and `make build` stop without the page's packages.
   - **B:** `make dev-backend` and `make test-backend` run through `uv run --extra server`, which installs the extra when it is missing; there is no separate step.
   - **C:** a third target, `make backend-setup`, which runs `uv sync --extra server`, as `make ui-setup` installs the page's packages; the two other targets stop without it. The stage names only two new targets.

   **Answered C by the engineer.** A later `uv sync` without the extra, such as the one of `make setup`, removes FastAPI again; `README.md` and the `Makefile`'s head comment say so (Requirements 11.6, 11.7, 12.3).
4. **`failure-before-start`: what the stage log shows when a request fails before the server's start event.** The engineer's rule (below) says a failure "ends the run; the chat shows a short error, the log shows 'Run N failed'". A refused request, and a server that cannot be reached, fail before any start event, so no run of the log is open and no number is given. Options:
   - **A (recommended):** such a failure adds no run to the log. The chat shows the short error, and the next question can be asked. The log keeps showing only what the server's stream passes on, and the run numbers keep counting the starts the server reported (UI stage 4, Requirement 5.9).
   - **B:** every failure shows a run in the log. WHEN no start has arrived, the page opens the run itself with the submitted question and access level, then closes it with "Run N failed". The page then writes a start line of its own beside the server's start event.

   **Answered A by the engineer.**

The engineer added two rules with the answers; the requirements below follow them:

- **"The frontend passes on the SSE messages as they come, with no analysis of their content or order. Failures follow one rule: an error message from the server, a lost connection, or a stream that closes without the answer ends the run; the chat shows a short error, the log shows 'Run N failed', and the next question can be asked."** The stage's list of failures includes "invalid response data or an invalid event sequence"; by this rule the page does not look for them, and such a stream fails only when it closes without the answer (Requirements 7.2, 8).
- **"`uv run pytest` passes without the extra `server`: it does not import the server's tests at all."** The server's tests are left out of the ordinary tests by their place, not by a marker that pytest reads only after it has imported them (Requirement 11.5).

Two answers of earlier UI stages are carried over as the reading of this stage; the engineer may reopen either:

- **Documentation** (UI stage 3, decision `docs-place`, answer A): no new document. The places are described in `docs/PROJECT_MAP.md`; the modules begin with a comment that says what they own; the HTTP/SSE contract is documented in the server's schemas module, its owner. `README.md` gains the commands, because the stage asks to document how to install and start both servers, and its "Development" table is where the commands are (Requirement 12).
- **The browser check** (UI stage 3, decision `browser-check`, answer A): the build first passes every check that needs no browser; then the engineer opens `http://127.0.0.1:5173` in their own browser and goes through a checklist (Requirement 14.2).

### How the stage is read

- **"The start of the query run, including the received question and access level."** The start event carries the question and the access level as the server received them, and the stage log's start line shows what the start event reports. The start line in the browser shows that the server received the submission ("Done when" item 6).
- **The three causes of a failure,** by the engineer's rule: an error message from the server, that is, a response with an error status (a refused request, or the Vite proxy's answer when the server is down) or an error event in the stream; a lost connection, that is, a request that reaches no server or a connection that breaks during the stream; and a stream that closes without the answer. Nothing else ends a run as failed.
- **"The frontend passes on the SSE messages as they come."** The server client hands each event, by its name, to the stage log's listener or to the chat as it arrives. It checks neither the payload nor the order; a payload it cannot read as JSON is not one of the three causes either, and the design names how it is passed over.
- **A failure after the start closes the run in the log** with "Run N failed", whether the server reports it (an error event) or the page meets it (a lost connection, a stream closed without the answer). The page reports the failure to the log itself, and only to the run whose start it passed on.
- **"The successful completion of the run" and "the complete cited answer"** come in one event, the answer event, which ends a successful stream. The page passes the end on and returns the answer when that event arrives, so the end line and the answer appear together, the end line first, and a stream that closes before them shows "Run N failed", never "Run N ended" (Requirements 4.1, 8.5).
- **"Each completed step must be delivered individually as the sample run progresses."** The server writes each step's event to the response when the step ends, and a client reading the stream receives it before the next step ends, not when the run ends.
- **"Verify progressive SSE delivery through a running HTTP server."** An automated test of `make test-backend` starts the server on a loopback port, reads the stream as it arrives and records when each event arrives. The browser check shows the same through the Vite proxy.
- **"Independent sequential requests."** Each request gets its own run, with its own start, steps and answer; nothing of one request reaches another's stream. Two requests at the same time stay out of scope ("Concurrent query execution within one frontend session").
- **The server's tests and the ordinary tests.** `uv run pytest` does not import the server's tests at all, so it passes without the extra and keeps its count; `make test-backend` runs the server's tests (the engineer's rule).
- **"The access level remains a query parameter, not an authenticated identity."** The server asks for no login, token or cookie, and trusts the access level of the request, as the command `query` does.
- **A stream that stays open without ending** is not among the stage's failures, and user-facing cancellation and retries are out of scope: the page sets no timeout of its own. A hung server keeps the running indicator; the build reports it as a known limit.
- **"OpenAPI documentation and Swagger UI"** are FastAPI's own, at its default paths on the server, `http://127.0.0.1:9300/docs` and `http://127.0.0.1:9300/openapi.json`; the Vite proxy forwards `/api` only.
- **"Update the demonstration answer's introductory line."** Only the words about who wrote the answer change: the server wrote it from sample data, and no RAG pipeline ran. The access level, the question and the rule that shows the question as typed stay.
- **"Remove the browser-side stand-in after the HTTP/SSE integration is operational."** `query-stand-in.ts` is deleted in this stage, after the page answers through the server.

### Left to the design

These are design questions; where one needs the engineer, the design brings it as a decision:

- the research the stage lists, with its sources: FastAPI's ways to stream SSE, validate a request, publish OpenAPI and test, with the versions that support Python 3.14; assistant-ui's `examples/with-react-router` and how it reads the stream with `eventsource-parser`; how `LocalRuntime` presents an error thrown by a `ChatModelAdapter`. The design does not read `crew-sdk-chat-lab` (the engineer's word): what the project takes from it, the repository's layout, is in `docs/UI_BRIEF.md`, sections 4.2 and 4.3;
- the event names, payloads, order and terminal behavior, within Requirement 4;
- the HTTP status and the body of a refused request, one form for every refusal;
- the mechanism that keeps the transport apart from the execution, and how the tests put another execution behind it (Requirement 6);
- the module of the server that holds the sample run, and the wording of the answer's first line;
- the frontend module that sends the request and reads the stream, what it does with an event it has no report for, and the contract type of a failure report;
- the short error of each cause in the chat, and the look of the failure line within Requirement 9.3;
- the commands of `make backend-setup`, `make dev-backend` and `make test-backend`; how `uv run pytest` leaves the server's tests unimported; and the one owner of the server's address, `127.0.0.1:9300`, which both `make dev-backend` and the Vite proxy need;
- how each failure case is produced for the browser check;
- how the build shows that the server works without Weaviate, an OpenAI key or Kiro Crew;
- the version of every new package and of every command-line tool the build runs.

### Scope

In scope:

- the server in `src/rag_advanced/server/`: the FastAPI application, `GET /health`, `POST /api/query`, its schemas, the server's sample run, and the boundary between transport and execution;
- the server's tests in `tests/server/`;
- the optional extra `server` in `pyproject.toml`, the pytest setting that keeps `uv run pytest` from importing the server's tests, and `uv.lock`;
- `make backend-setup`, `make dev-backend` and `make test-backend`, and the `Makefile`'s head comment;
- in `src/ui/`: the `/api` proxy in `vite.config.ts`; `eventsource-parser`; the module that talks to the server; the contract's failure report; the runtime module; the stage log's state and component, for the failure line only; the removal of the stand-in;
- `docs/PROJECT_MAP.md`, `README.md`, and the head comments of Requirement 12;
- the checks: `make test-backend`, `uv run pytest`, `make build`.

Out of scope:

- everything in the stage's "Out of Scope": a real RAG run, an OpenAI client or model call, a Weaviate connection or collection check, yapypl's traces and spans, what a step took and gave, rows that open, token streaming, WebSockets, storage of the conversation or the log, authentication and authorization, concurrent queries of one page, production deployment, automatic retries and SSE reconnection, user-facing cancellation;
- a client-side timeout;
- `vite preview` and a production build served by FastAPI;
- every file under `src/rag_advanced/` outside `server/`, every existing test, `evals/`, `settings.toml` and `src/rag_advanced/settings.py`;
- `docs/UI_BRIEF.md`, `docs/HOMEWORK_BRIEF.md` and the stage documents: a mismatch is reported, not edited;
- any commit or push, any model call, any command against Weaviate or Docker, any install outside the project's `.venv/` and `src/ui/node_modules/`.

## Glossary

- **Stage document**: `docs/ui-stages/ui-stage-5-server-with-sample-data.md`.
- **Server**: the FastAPI application in `src/rag_advanced/server/`, at `http://127.0.0.1:9300`.
- **Extra**: the optional dependency group `server` of `pyproject.toml`, which brings FastAPI.
- **Frontend project**: the npm project in `src/ui/`.
- **Request**: one submitted question with the access level selected when it was submitted; on the wire, the JSON body of `POST /api/query`.
- **Refused request**: a request the server answers with an HTTP error before any event.
- **Event**: one Server-Sent Event of the server's response, with its name and its JSON payload.
- **Stream**: the events of one response, in order, up to its terminal event.
- **Terminal event**: the last event of a stream: the answer on success, the error on failure.
- **Run**: what one accepted request starts on the server: its start, its note, its steps, reported one by one, and its end, then the answer; or a failure.
- **Step**: one processor of the query pipeline, as the run reports it when it ends: its name and its duration.
- **Sample run**: the server's record of the run of UI stage 4: the note, the steps with their durations, the answer's fixed body, the rule of its first line and its sources; its start and the first line take the access level and the question from the request.
- **Query execution**: what runs a checked request and reports its run; in this stage the sample run, from UI stage 6 the query pipeline.
- **Transport**: the endpoint, the event stream and the serialization of the events.
- **Failure**: the end of a request by one of the three causes of the engineer's rule: an error message from the server, a lost connection, or a stream that closes without the answer.
- **Server client**: the one module of the frontend that sends the request and reads the stream, in the stand-in's place; it passes each event on as it arrives.
- **Report**: what the server client passes to the stage log's listener: a start, a note, a step, an end or a failure, as `QueryRunReport` of the contract.
- **Stage log**, or **log**: the band below the chat that shows the runs of the page (UI stage 4).
- **End line**: "Run N ended", the line that closes a run that succeeded.
- **Failure line**: "Run N failed", the line that closes a run that failed after its start, in the place of the end line (decision `failed-run-line`, answer B).
- **Runtime module**: `src/ui/src/runtime/query-runtime-provider.tsx`.
- **Ordinary Python tests**: `uv run pytest`, which leaves out the markers `integration` and `weaviate` and does not import the server's tests.
- **Change set**: every file the build adds, changes or deletes against the commit it starts from, which it records, apart from `.venv/`, `src/ui/node_modules/` and `src/ui/dist/`.

## Requirement 1: The server

**User story:** As the engineer, I want a FastAPI server beside the commands of the project, so that the page gets its runs and answers from a backend that UI stage 6 connects to the query pipeline.

#### Acceptance criteria

1. THE server SHALL be a FastAPI application whose module is `src/rag_advanced/server/main.py`, an entry point of the Python project beside its commands, built with Python, uv, Pydantic v2 and pytest.
2. FastAPI SHALL come only through the extra `server`. THE commands `migrate`, `doctor`, `ingest` and `query`, the eval and the ordinary Python tests SHALL work as before without the extra.
3. THE server SHALL start and answer with no `OPENAI_API_KEY`, no `.env`, no running Weaviate, no query pipeline built and no Kiro Crew. IT SHALL create no OpenAI client, open no Weaviate connection, build no pipeline and read no `.env`, when it starts or when it answers.
4. THE server SHALL listen on `127.0.0.1:9300` only.
5. THE server SHALL publish FastAPI's OpenAPI document and Swagger UI at their default paths, `/openapi.json` and `/docs`, and they SHALL describe `GET /health`, `POST /api/query`, the request schema and the body of a refused request.
6. THE server SHALL add no CORS middleware and send no CORS header.

## Requirement 2: The health endpoint

**User story:** As the engineer, I want to ask the server whether it is up, so that I know it serves before I open the page.

#### Acceptance criteria

1. WHEN `GET /health` is called, THE server SHALL answer with status 200 and a JSON body, named by the design, that says the HTTP server works.
2. `GET /health` SHALL call no model, connect to no Weaviate, read no settings file and run no query.

## Requirement 3: The query endpoint

**User story:** As a visitor, I want my question and the access level I chose to reach the server and be checked as the command `query` checks them, so that the server answers what I asked, at my access level, or says why it will not.

#### Acceptance criteria

1. THE server SHALL answer `POST /api/query`, whose body is a JSON object with `question` and `access_level`.
2. THE server's request schema SHALL take exactly these two fields, both texts. A request without one of them, with another field, or with a value that is not a text SHALL be refused.
3. THE server SHALL then check the request with `check_query_request` of the query application and `[access]` of `settings.toml`, both unchanged, and SHALL refuse a request it refuses, with its line ("access denied: …" or "invalid request: …") (decision `request-check`, answer A).
4. IF the access level is not a key of `[access]`, THEN THE server SHALL refuse the request, and SHALL NOT serve it at another access level.
5. A refused request SHALL get an HTTP error response before any event: a client-error status named by the design, and a JSON body in one form for every refusal, named by the design, whose message says what was refused. IT SHALL open no stream and start no run.
6. THE server SHALL take the access level as a parameter of the request, and SHALL ask for no login, token or cookie.
7. WHEN a request is accepted, THE server SHALL start exactly one run for it.

## Requirement 4: The event stream

**User story:** As the engineer, I want the server to stream each run as events in a format its schemas define, so that the page shows each step as it ends and UI stage 6 keeps the same format.

#### Acceptance criteria

1. WHEN a request is accepted, THE server SHALL answer with one response of type `text/event-stream`, which carries the run's events in this order: the start, with the question and the access level as the server received them; the note; one event for each step, in the order of Requirement 5.1, with the step's name and its duration; then the answer event, which marks the successful completion of the run and carries the whole cited answer, its text and its sources.
2. EACH stream SHALL end with exactly one terminal event: the answer when the run succeeds, the error of Requirement 8.4 when it fails. No event SHALL follow the terminal event, and THE server SHALL end the response after it.
3. THE server SHALL write each step's event to the response when the step ends, before the next step starts; a client reading the stream SHALL receive it then, not when the run ends.
4. THE answer SHALL be sent whole, in one event; no part of it SHALL be streamed as tokens.
5. THE server's schemas, Pydantic v2 models in `src/rag_advanced/server/query/schemas.py`, SHALL define the request and every event: its name and its payload. EVERY event the server writes SHALL be serialized from them.
6. THE design SHALL define the event names, the payloads, the order and the terminal behavior, and Requirement 12.2 SHALL document them.
7. THE wire format SHALL be the server's own; `QueryRunReport` of the frontend's contract SHALL NOT be taken as the wire format.

## Requirement 5: The sample run on the server

**User story:** As the engineer, I want the server to play the sample run of UI stage 4 from one record of its own, so that the page shows the same run as before, now from the server.

#### Acceptance criteria

1. THE sample run SHALL report these steps, in this order, with these durations: `query-embedding` 400 ms, `subject-planning` 300 ms, `retrieval` 500 ms, `reranking` 900 ms, `answering` 1400 ms, `citation` 300 ms.
2. THE server SHALL wait each step's duration before it sends that step's event, so that the steps arrive one by one, 3.8 seconds in all.
3. THE note SHALL be the note of UI stage 4, unchanged: "Demonstration run: the steps and their durations are a sample; no pipeline ran."
4. THE answer's body, its Markdown, its inline citations and its sources SHALL be those of `SAMPLE_RUN` in `src/ui/src/query/query-stand-in.ts` at commit `a977245`, unchanged; the design SHALL quote them.
5. THE answer's first line SHALL say that the server wrote it from sample data and that no RAG pipeline ran, and SHALL name the access level and the question as the server received them; the question SHALL read as typed: its line breaks as spaces, every ASCII punctuation mark escaped, as `literalMarkdown` does today. THE design SHALL name the wording.
6. THE sample run SHALL be deterministic: every run reports the same note, steps, order, durations, body and sources; the question and the access level change only the start and the answer's first line; no random value, clock or counter goes into it.
7. THE sample run SHALL have one owner on the server: one place holds the note, the step names, their order, their durations, the answer's body, the rule of its first line and its sources. No other module of the server or of the frontend SHALL hold a copy; the tests may state the expected values to pin them.
8. THE sample run SHALL call no model, open no Weaviate connection, read no `.env` and build no pipeline.

## Requirement 6: The boundary between transport and execution

**User story:** As the engineer, I want the server's stream apart from what runs the query, so that UI stage 6 puts the query pipeline in the sample run's place without changing the stream or the page.

#### Acceptance criteria

1. THE transport SHALL be kept apart from the query execution: the endpoint passes the checked request to a query execution, which reports the run, and writes what it reports as events.
2. THE sample run SHALL be one query execution behind this boundary. THE endpoint and the serialization of the events SHALL hold no sample value and no wait.
3. THE server's tests SHALL put another query execution behind the boundary, through the mechanism the design names, among them one that fails after its start, and SHALL check the stream of each.
4. THE design SHALL state the result for UI stage 6 only, and SHALL list no file for it: the query pipeline can take the sample run's place without a change to the request, the events, or the frontend's presentation of a successful run.
5. THE stage SHALL add nothing of UI stage 6: no pipeline built, no OpenAI client, no Weaviate connection, no reading of yapypl's traces or spans.

## Requirement 7: The page on the server

**User story:** As a visitor, I want the page to send my question to the server and show its run and answer as before, so that the page works the same with a real backend behind it.

#### Acceptance criteria

1. THE server client SHALL send one `POST /api/query` per submitted question, to the page's own origin, with `fetch`, and SHALL read the response with `eventsource-parser`, as assistant-ui's `examples/with-react-router` reads its stream; THE design SHALL quote that example.
2. THE server client SHALL pass each event on as it arrives, by its name: the start, the note and each step as their reports to the stage log's listener; the answer event as the end report, then as the `QueryAnswer` it returns. IT SHALL check neither the content nor the order of the events (the engineer's rule). IT SHALL be the one module of the frontend that knows the wire format.
3. THE runtime module SHALL keep assistant-ui's `LocalRuntime` and its `ChatModelAdapter`. THE adapter SHALL pass the newest question and the access level captured at submission to the server client, with the stage log's listener, and SHALL return the answer as one message, the text then one document source per source, as before. THE runtime module SHALL be the only module that imports the server client.
4. THE runtime SHALL keep owning the messages: no other message store and no other runtime SHALL be added, and no other mechanism of the frontend SHALL run a query.
5. THE start line SHALL show the question and the access level that the server's start event reports.
6. THE stand-in, `src/ui/src/query/query-stand-in.ts`, SHALL be removed once the page answers through the server. No source of the frontend SHALL hold a step name, a duration, the note, the answer's text or a source of the sample run, or pace a run with a timer.
7. THE page SHALL request nothing outside its own origin; it SHALL use no `EventSource`, no `WebSocket` and no `navigator.sendBeacon`, and SHALL repeat no request.

## Requirement 8: Failed requests and interrupted runs

**User story:** As a visitor, I want a question that fails to say so and let me ask the next one, so that a failure never leaves the page running or looking successful.

#### Acceptance criteria

1. THE page SHALL end a request as failed on exactly three causes (the engineer's rule): an error message from the server, that is, a response with an error status or an error event in the stream; a lost connection, that is, a request that reaches no server or a connection that breaks during the stream; and a stream that closes without the answer event. Nothing else SHALL end a request as failed, and THE page SHALL check neither the content nor the order of the events.
2. ON a failure, THE chat SHALL show a short error in assistant-ui's error presentation, with words named by the design for each cause; THE running indicator SHALL stop; and THE composer SHALL take the next question.
3. IF the request fails after the page has passed on the server's start event, THEN THE log SHALL close that run with the failure line. IF it fails before, THEN THE log SHALL add no run (decision `failure-before-start`, answer A).
4. IF the run fails on the server after its start, THEN THE server SHALL send an error event with a short message, named by the design, as the stream's terminal event, SHALL end the response, and SHALL write the exception to its own console only.
5. THE failure line SHALL stand in the place of the end line and SHALL say "Run N failed", with the run's number and nothing more (decision `failed-run-line`, answer B). IT SHALL be counted as one line by the cap of 500. A failed run SHALL show no end line and no answer.
6. THE earlier messages and runs SHALL stay as they are. THE page SHALL NOT show a sample answer of its own, SHALL NOT repeat the request, and SHALL report a failure only to the run of the request that failed.
7. THE chat SHALL use assistant-ui's existing error presentation, the Thread's `MessageError`. ANY other change of presentation for failures, beyond the failure line, SHALL be named in the design and brought to the engineer.
8. No traceback, exception text, file path, setting value or secret SHALL reach the page: the server SHALL send only the fixed messages the design names and the lines of `check_query_request`, which name only the request's own values and the access levels.

## Requirement 9: The chat and the log of UI stage 4

**User story:** As a visitor, I want a successful question to look exactly as it did in UI stage 4, so that the server changes where the run comes from and nothing else.

#### Acceptance criteria

1. Requirements 1, 4 and 6 of [`.kiro/specs/ui-stage-4-stage-log-on-a-stand-in/requirements.md`](../ui-stage-4-stage-log-on-a-stand-in/requirements.md), and its Requirements 5.2, 5.6 and 5.9, SHALL still hold for a successful run, with the server's stream in the stand-in's place: the log, its numbered runs and their lines, the running indicator, the answer whole after the last step and the end, the access level captured at submission, the empty page after a reload, the cap of 500 lines with the oldest runs dropped whole, the runs numbered by the starts since the page opened, and no second question while one runs.
2. A successful run SHALL show the same start line, note, rows, durations, end line, answer and sources list as in UI stage 4, apart from the answer's first line of Requirement 5.5.
3. THE log's component SHALL change only to draw the failure line, which SHALL take its colours from the theme's variables, with no colour literal and no colour class of Tailwind's own palette. No other presentation component SHALL change unless Requirement 8.7 brings the change to the engineer.
4. THE log's state SHALL keep its owner, its numbering, its count of lines and its cap; IT SHALL change only to close a run with a failure.
5. THE answer SHALL NOT be generated or shown word by word.

## Requirement 10: Dependencies

**User story:** As the engineer, I want every new package pinned, justified and kept out of the commands that do not need it, so that every install gives the same server and page and the RAG installs as before.

#### Acceptance criteria

1. `pyproject.toml` SHALL gain the optional extra `server` with FastAPI, with its standard set, which brings Uvicorn and the `fastapi` command, in the form the design names. `dependencies` of the project SHALL NOT change. `uv.lock` SHALL be written by uv only.
2. No other Python package SHALL be added unless the design names it with the requirement it serves; the server's tests SHALL use pytest and FastAPI's `TestClient`.
3. `eventsource-parser` SHALL be added to `dependencies` of `package.json` at an exact version. EVERY entry of `package.json` SHALL stay an exact version; `package-lock.json` SHALL be the resolution that `npm ci` installs; no install SHALL use `--force` or `--legacy-peer-deps`; AFTER the install, `npm ls --all` in `src/ui/` SHALL exit with 0.
4. No other npm package SHALL be added unless the design names it with the requirement it serves. None SHALL be added of: the Vercel AI SDK (`ai`, `@ai-sdk/*`), `@assistant-ui/react-ai-sdk`, an assistant-ui cloud package, an LLM provider SDK, a router, a state library, an HTTP client library or a test framework.
5. No dependency SHALL come from Kiro Crew, the Crew App SDK, the Crew Gateway or crew-sdk-chat-lab, and none SHALL point to a path outside the repository.
6. EVERY new package SHALL support the project's Python (`>=3.14`) or the frontend's toolchain, as the design shows from its release notes; every command-line tool the build runs from a registry SHALL run at an exact version named in the design.

## Requirement 11: Development commands and configuration

**User story:** As the engineer, I want to install the server's packages, start the server and test it with one command each, beside the page's commands, so that I develop the two together the way I set up the page today.

#### Acceptance criteria

1. `vite.config.ts` SHALL forward every request whose path starts with `/api` to `http://127.0.0.1:9300`. ITS `host`, `port`, `strictPort`, plugins and `@` alias SHALL NOT change.
2. THE page SHALL be served on `127.0.0.1:5173` only, and THE browser SHALL reach the server only through the page's origin.
3. `make ui-setup`, `make dev` and `make build` SHALL keep their recipes.
4. `make dev-backend` SHALL start the server at `http://127.0.0.1:9300`, reloading on a change of its code, and SHALL stop with an error when the port is taken.
5. `make test-backend` SHALL run the server's tests and SHALL exit with 0 when they pass. `uv run pytest` SHALL NOT import the server's tests, and SHALL pass whether the extra is installed or not (the engineer's rule).
6. `make backend-setup` SHALL install the extra with `uv sync --extra server`; it SHALL be the only target that installs the extra. `make dev-backend` and `make test-backend` SHALL NOT install it: WHEN FastAPI is not installed, EACH SHALL stop with a message that names `make backend-setup` and exit with a code other than 0 (decision `backend-install`, answer C).
7. THE `Makefile`'s head comment SHALL list `make backend-setup`, `make dev-backend` and `make test-backend`, and SHALL say that a later `uv sync` without the extra, such as the one of `make setup`, removes it.
8. AFTER `make backend-setup`, `make test-backend`, `make build` and a run of `make dev` and `make dev-backend`, `git status` SHALL show no generated file outside the change set of Requirement 13.1. `.gitignore` SHALL change only WHEN a file generated in this stage is not yet ignored.

## Requirement 12: Documentation

**User story:** As the engineer, or an agent new to the project, I want the server, its contract and the way to run it written down, so that UI stage 6 starts from them without reading this spec.

#### Acceptance criteria

1. `docs/PROJECT_MAP.md` SHALL show the actual structure: `src/rag_advanced/server/` and each of its modules, `tests/server/`, the server client, no stand-in, and `docs/ui-stages/` with the five stage documents. ITS table SHALL describe each new or changed place with what it holds and its purpose, among them the rows of the `Makefile` (`backend-setup`, `dev-backend`, `test-backend`), `pyproject.toml` (the extra `server`, and the setting that keeps `uv run pytest` from importing the server's tests), `src/ui/` and `src/ui/src/query/`.
2. THE server's schemas module SHALL begin with the documentation of the HTTP/SSE contract, its owner: the endpoint, the request, each event's name and payload, their order, the terminal events, the refusal response and the failure semantics.
3. `README.md`, "Development", SHALL say how to install the extra, with `make backend-setup`, and that a later `uv sync` without it, such as the one of `make setup`, removes it; how to start the server and the page, each in its own terminal, with their addresses, how to run the server's tests, and where Swagger UI is; and that the server makes no model call in this stage.
4. THE server's modules, the server client and the runtime module SHALL each begin with a comment that says what it owns, who reads it, and, where it applies, the result for UI stage 6: the query pipeline takes the sample run's place behind `QueryExecution`, and the events and the page do not change. No new document SHALL be added.
5. `docs/UI_BRIEF.md`, `docs/HOMEWORK_BRIEF.md` and the stage documents SHALL NOT change. A mismatch the build finds in them SHALL be reported with its line and a proposed wording, such as section 9 ("UI stage 5 is next") and OQ-2, which this stage resolves.
6. THE map SHALL list no place of a later stage.

## Requirement 13: The change set

**User story:** As the engineer, I want this stage to add the server and change the page, the map and the commands only, so that the RAG, its commands, its eval and its settings work as before.

#### Acceptance criteria

1. THE change set SHALL be: the new files under `src/rag_advanced/server/` and `tests/server/`; `pyproject.toml` and `uv.lock`; the `Makefile`; the new, changed and deleted files of the frontend project under `src/ui/`; `docs/PROJECT_MAP.md`; `README.md`; `.gitignore`, only under Requirement 11.8; and this spec's own files.
2. No file under `src/rag_advanced/` outside `server/`, under `tests/` outside `server/`, or under `evals/`, `scripts/`, `data/`, `devenv/`, `.agents/`, `.claude/` or `.kiro/steering/` SHALL change; nor `settings.toml`, any `CLAUDE.md`, `docs/UI_BRIEF.md`, `docs/HOMEWORK_BRIEF.md`, `docs/ENGINEERING_CASE_STUDY.md`, the stage documents, the homework specs or the specs of UI stages 1 to 4.
3. THE build SHALL call no model, run no command against Weaviate or Docker, read no `.env`, and make no commit or push. IT SHALL install packages only into the project's `.venv/` and `src/ui/node_modules/`.
4. `uv run pytest` SHALL pass as before the build, with the same count of passed tests.
5. THE files that were untracked before the build ("Files outside this stage") SHALL stay as they are, and the check of the change set SHALL list them apart.

## Requirement 14: Acceptance

**User story:** As the engineer, I want each item of the stage's "Done when" checked, so that I can accept the stage and start UI stage 6.

#### Acceptance criteria

1. EACH item of the stage's "Done when" SHALL be met by the requirements and checked as follows. The checks marked "browser" are made by the engineer, as 14.2 says.

   | Done when | Requirements | Check |
   | --- | --- | --- |
   | 1. The server starts with `make dev-backend` at `http://127.0.0.1:9300` | 1.4, 11.4, 11.6 | after `make backend-setup`, the listening address shown by `lsof`, `127.0.0.1:9300` only; the stop of 11.6 shown without FastAPI as the design names |
   | 2. `GET /health` responds successfully | 2 | `curl -i http://127.0.0.1:9300/health`; the server's test |
   | 3. OpenAPI and Swagger UI are available | 1.5 | `curl` of `/openapi.json` lists both endpoints and the schemas; `curl` of `/docs` returns Swagger UI's page |
   | 4. The page starts with `make dev` at `http://127.0.0.1:5173` | 11.2, 11.3 | the listening address shown by `lsof`; `curl http://127.0.0.1:5173/` returns `index.html` with `<title>NovaOps RAG</title>` |
   | 5. A submission sends one `POST /api/query` through the Vite proxy | 7.1, 7.7, 11.1 | `curl -N` of `http://127.0.0.1:5173/api/query` returns the stream; browser: the network panel shows one `POST /api/query` to `127.0.0.1:5173` per question and no other request outside the origin |
   | 6. The server receives the question and the access level | 3, 4.1, 7.5 | the server's tests of the start event for both access levels; browser: each start line shows the question and the access level as submitted |
   | 7. The server reproduces the sample run of UI stage 4 | 5 | the server's tests compare every event with 5.1 to 5.5 and the values the design quotes |
   | 8. The log shows each step progressively from the stream | 4.3, 5.2 | the live-server test: the times at which the step events arrive; `curl -N` through the proxy with the time of each line; browser: the rows appear one by one |
   | 9. The answer appears after the run's successful completion | 4.1, 4.2, 7.2 | the server's tests of the order; browser: the end line, then the answer, whole |
   | 10. The successful run looks as before | 9 | the diff of the log's component and state shows only the failure; browser: the checklist of a successful run |
   | 11. Sequential queries keep the chat and the numbered runs | 3.7, 9.1 | the server's test of two requests in a row; browser: three questions, with both access levels, each answered once, in order, runs 1 to 3 |
   | 12. The log keeps its cap of 500 lines and drops whole runs | 8.5, 9.1, 9.4 | the check of the cap the design names, with failed runs among the runs; the result quoted |
   | 13. Refused requests and failed or interrupted runs end the running state and let the next question in | 8.1 to 8.4, 8.6 | the server's tests of refusals and of the failing execution; browser: each of the three causes, produced as the design names, before and after a start, then a question that succeeds |
   | 14. Failed runs are not shown as successful | 8.3, 8.5 | browser: a failed run shows its failure line, no end line and no answer |
   | 15. The stand-in and the duplicate sample data are removed | 5.7, 7.6 | `query-stand-in.ts` deleted; a search of `src/ui/src/` for the step names, the note, the answer's body and the sources finds nothing |
   | 16. The contract lets UI stage 6 put the query pipeline in the sample run's place | 6 | the tests of 6.3; the design's note on UI stage 6 |
   | 17. `make test-backend` passes | 11.5 | its exit code and count quoted |
   | 18. TypeScript verification and `make build` succeed | 10.3, 11.3 | `make build` exits with 0; `npm ls --all` exits with 0 |
   | 19. The Python regression tests pass | 11.5, 13.4 | `uv run pytest` before and after, the counts compared; with the extra installed, its collection lists no test of `tests/server/` |
   | 20. The application works without Weaviate, OpenAI calls or Kiro Crew | 1.3, 5.8, 6.5, 10.5 | as the design names: the server started without the key, and a search of the server's package for an OpenAI client, a Weaviate connection and a pipeline; `pyproject.toml` and `package.json` hold nothing of 10.5 |
   | 21. The server, the contract and the workflow are documented | 12 | the new rows of `docs/PROJECT_MAP.md`, the contract's documentation, the lines of `README.md` and the head comments quoted |

2. THE browser checks SHALL be made by the engineer in their own browser (carried over from UI stage 3's decision `browser-check`, answer A). THE build SHALL first pass every check of 14.1 that needs no browser; THEN it SHALL start `make dev-backend` and `make dev`, and SHALL stop and ask the engineer to open `http://127.0.0.1:5173` and go through a checklist that the tasks give, one line per check marked "browser" in 14.1, together with: the note below each start line; the access level changed during a run (UI stage 4, Requirement 4.7); and a console with no error other than the failures produced on purpose. THE report SHALL record the engineer's answer for each line, and SHALL NOT claim a check that the engineer did not report. THE build SHALL use no browser of its own and add no browser tool.
3. THE final report SHALL follow "Required report" of the Implementation Agent Rules, SHALL give the full path of every file written, changed or removed, and SHALL list any problem outside this stage that the build finds, among them the limit of a hung server and the chunk-size warning of `make build`, without fixing it.

## Non-functional requirements

1. **Cost.** No model call and no paid service. FastAPI, Uvicorn and `eventsource-parser` come from PyPI and the public npm registry, at no charge.
2. **Reproducibility.** The extra resolved in `uv.lock`; exact versions in `package.json` and the resolution in `package-lock.json`; an exact version of each command-line tool the build runs.
3. **One owner per concept.** The access levels and the rule of a request in `[access]` and `check_query_request`; the wire format in the server's schemas; the sample run in one record on the server; the transport apart from the execution; the knowledge of the wire format in the frontend in the server client; the messages in the runtime; the runs, their numbers, the count of lines and the cap in the log's state; the places in `docs/PROJECT_MAP.md`.
4. **Security.** Both servers listen on loopback only; no CORS; nothing of a traceback, a file path, a setting or a secret reaches the page; the server reads no `.env`.
5. **Accessibility.** The failure line is text, read as such by a screen reader; the chat's error is assistant-ui's.
6. **Local only.** The page requests nothing outside its own origin; the server calls nothing outside the machine.
7. **Style.** The new and changed texts are in English, in the plain style of the existing documents: short sentences, names in backticks.
