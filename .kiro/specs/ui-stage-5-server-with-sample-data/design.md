# Design: UI stage 5, Server with sample data

## Overview

A FastAPI server in `src/rag_advanced/server/` takes over the sample run of UI stage 4. `POST /api/query` checks the request with the query application's own check, passes it to a query execution, and streams what the execution reports as Server-Sent Events: the start, the note, one event per stage as it ends, and the answer. The sample run is one query execution, `SampleQueryExecution`, which holds the one record of the sample and waits each stage's duration with `asyncio.sleep`. The endpoint knows nothing of the sample. For UI stage 6 the design states the result only (the engineer's word): the query pipeline takes the sample run's place behind `QueryExecution`, and the events and the page do not change.

In the page, a new module, the server client, takes the stand-in's place with the same function, `answerQuery(request, runReportListener)`. It sends one `fetch` per question to `/api/query`, which the Vite dev server forwards to `127.0.0.1:9300`, reads the stream with `eventsource-parser`, and passes each event on as it arrives. The chat and the stage log stay as UI stage 4 left them, but for one line: a run that fails after its start closes with "Run N failed".

```text
browser 127.0.0.1:5173
  QueryRuntimeProvider (runtime/query-runtime-provider.tsx)
    useLocalRuntime(adapter) ── owns the messages
    adapter.run → answerQuery(request, stageLogDispatch)        (query/query-server-client.ts)
       fetch POST /api/query {"question", "access_level"}
       ── Vite proxy /api ──> 127.0.0.1:9300
                              server/main.py: app, lifespan (settings.toml), GET /health
                              server/query/router.py: POST /api/query
                                 checked_query_request: QueryRequestBody, then check_query_request
                                    refused → 422 {"detail": "<line>"}, no stream
                                 query_execution() → SampleQueryExecution  (server/query/sample_query_execution.py)
                                 EventSourceResponse: one event per item the execution yields
       <── text/event-stream ──
          data: {"type":"start","question":"…","access_level":"employee"}
          data: {"type":"note","text":"Demonstration run: …"}
          data: {"type":"stage","name":"query-embedding","duration_ms":400}     after 0.4 s
          …                                                                     … 3.8 s in all
          data: {"type":"answer","text":"**Demonstration answer:** …","sources":[…]}
       createParser.onEvent: start → report start; note → note; stage → step; answer → end, then the answer
       failure (error status, error event, lost connection, closed without answer)
          → report failure when a start was passed on → throw Error(short message)
    LocalRuntime: the answer as one message, or the error in the Thread's MessageError
    StageLog: Run 1 · employee · … / note / rows / "Run 1 ended" or "Run 1 failed"
```

## How the requirements are read

1. **The checked request (3.2, 3.3, decision `request-check` A).** The schema comes first, as Requirement 3 orders it: `QueryRequestBody` takes exactly `question` and `access_level`, both texts. A body that is not a JSON object, lacks a field, has another field, or holds a value that is not a text is refused with the schema's line. A body that passes is then checked by `check_query_request`, unchanged, which refuses an access level that is not a key of `[access]` and a blank question with its own line. So a missing `access_level` reads "invalid request: field 'access_level' is missing" on the server and "access denied: the request has no 'access_level'" in the command `query`; both refuse it.
2. **The event's name (4.5, decision `event-name` A).** The name of an event is the field `type` of its JSON payload, and the stream uses no SSE `event:` field.
3. **"An error message from the server" (8.1).** Any response with an error status: the server's 422, and the 502 with which Vite's proxy answers when nothing listens on `127.0.0.1:9300` (F6). The chat shows the refusal's `detail` when the body holds one, and a fixed text with the status otherwise.
4. **"Passes on the SSE messages as they come" (7.2, the engineer's rule).** The server client parses each event's data as JSON, because the payload is JSON, and hands it on by its `type`. It checks no field, no order and no count. Data that is not JSON, and a `type` it has no report for, are passed over, as assistant-ui's example skips data that is not JSON (F3).
5. **No cancellation (out of scope).** The Thread has no cancel button and the page switches no thread, so `LocalRuntime` never aborts a run. The server client takes no abort signal; one would add a path that no part of the page can start.
6. **"The answer appears after the run's successful completion" (Done when 9).** On the `answer` event the server client reports the end, then returns the answer. The end line and the answer appear in the same turn of the page, the end line first.
7. **The sample's numbers.** The durations are the server's data; the start, the note, the rows and the end line of a successful run read as in UI stage 4. A sample run still has 9 lines, so the cap keeps 55 whole runs once the log is full; a failed run has 1 line for its failure, as a successful one has 1 for its end.

## Research findings

Read on 2026-12-07. Two fetches of public pages: FastAPI's documentation and its PyPI entry (F1), and assistant-ui's example `examples/with-react-router` on GitHub (F3). Registry queries: `npm view eventsource-parser` (F4) and `uv pip compile` of FastAPI's extras, which resolves without installing (F2). Everything else from the repository and the installed packages: `@assistant-ui/react` `0.15.38`, `@assistant-ui/core` `0.3.38`, `vite` `8.4.1`, and the project's environment with `pytest` `9.2.0` and `pydantic` `2.14.4`. `crew-sdk-chat-lab` is not read (the engineer's word): the repository's layout comes from `docs/UI_BRIEF.md`, sections 4.2 and 4.3.

### F1. FastAPI (Requirements 1, 3, 4, 6, 10.1, 11.4)

- **Version.** PyPI, `https://pypi.org/pypi/fastapi/json`: `info.version` "0.165.2", released 2026-12-05; `requires_python` ">=3.11"; the classifiers include "Programming Language :: Python :: 3.14". The release notes name "Support free-threaded Python 3.14t" (0.136.0) and "Fix TYPE_CHECKING annotations for Python 3.14 (PEP 649)" (0.128.1).
- **Server-Sent Events are FastAPI's own** (`https://fastapi.tiangolo.com/tutorial/server-sent-events/`): "Added in FastAPI 0.135.0." "To stream SSE with FastAPI, use `yield` in your *path operation function* and set `response_class=EventSourceResponse`", imported "from `fastapi.sse`". "If you declare the return type as `AsyncIterable[Item]`, FastAPI will use it to **validate**, **document**, and **serialize** the data using Pydantic." "The `data` field is always encoded as JSON." For an SSE `event:` field: "you can yield `ServerSentEvent` objects instead of plain data", such as `ServerSentEvent(data=item, event="item_update")`. Under "Technical Details": a keep-alive `ping` comment "every 15 seconds when there hasn't been any message", "`Cache-Control: no-cache`", and "`X-Accel-Buffering: no` to prevent buffering in some proxies". The page says nothing of client disconnects.
- **`fastapi dev`** (`https://fastapi.tiangolo.com/fastapi-cli/`): "By default, **auto-reload** is enabled … It also listens on the IP address `127.0.0.1`." The app is found from "a `pyproject.toml` file like: `[tool.fastapi] entrypoint = "main:app"`", which "is recommended". The page does not document `--host` and `--port`; the build checks them with `fastapi dev --help` before it writes `make dev-backend` (task 2).
- **Overriding a dependency in tests** (`https://fastapi.tiangolo.com/advanced/testing-dependencies/`): "your **FastAPI** application has an attribute `app.dependency_overrides`, it is a simple `dict`", keyed by the original dependency function; reset with "`app.dependency_overrides = {}`".
- **Testing.** "Use the `TestClient` object the same way as you do with `httpx`." The pages read do not show how to test a stream; the tests read it with HTTPX's `stream()` and `iter_lines()`.

### F2. The extra and the packages it brings (Requirements 10.1, 10.2, 10.6)

`uv pip compile` for Python 3.14, on 2026-12-07:

- `fastapi[standard]` resolves 59 packages: `fastapi` 0.165.2, `fastapi-cli` 0.0.34, `uvicorn` 0.55.0, `starlette` 1.10.0, `httpx` 0.29.0, and `fastapi-cloud-cli` 0.29.0, which brings `sentry-sdk` 3.0.2, `agent-detector`, `detect-installer`, `fastar` and `rignore`.
- `fastapi[standard-no-fastapi-cloud-cli]` resolves 53: the same without `fastapi-cloud-cli` and the five packages it brings. It keeps `fastapi-cli` (the `fastapi dev` command), `uvicorn` with `uvloop`, `httptools`, `watchfiles` and `websockets`, and `httpx`, which `TestClient` needs.

Both agree with the project's `pydantic` 2.14.4 and `anyio` 4.16.0. Whether `fastapi-cloud-cli` or `sentry-sdk` sends anything when installed but not run is not checked. Decision `fastapi-extra` chooses between the two.

### F3. How assistant-ui's example reads the stream (Requirement 7.1)

`examples/with-react-router/app/MyRuntimeProvider.tsx` in `https://github.com/assistant-ui/assistant-ui` (MIT), with `eventsource-parser` `^4.1.3` in its `package.json`. It sends `fetch("/api/chat", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(…) })`, throws on `if (!response.ok)`, then reads the body:

```tsx
const reader = response.body?.getReader();
const decoder = new TextDecoder();
const parser = createParser({
  onEvent: (event: EventSourceMessage) => {
    …
    try {
      events.push(JSON.parse(event.data) as SSEEvent);
    } catch {
      // Skip invalid JSON
    }
  },
});
…
  const result = await reader.read();
  if (result.done) break;
  parser.feed(decoder.decode(result.value, { stream: true }));
```

Its events carry their name in the JSON field `type` and no SSE `event:` field; its backend sends `Content-Type: text/event-stream` and `Cache-Control: no-cache`. The example's runtime is `useExternalStoreRuntime`; this page keeps `LocalRuntime` (UI stage 3) and takes only the reading of the stream, as `docs/UI_BRIEF.md`, section 8, says.

### F4. `eventsource-parser` (Requirements 7.1, 10.3)

`npm view eventsource-parser`: version 4.1.3, the `latest` tag; MIT; `engines.node` ">=22.12", met by the Node.js 22.13 or later of `README.md`; no dependency. Its README: "You create an instance of the parser, and *feed* it chunks of data … and the parser emits parsed messages once it receives a complete message", with `createParser({onEvent})` and `parser.feed(chunk)`; comments, such as FastAPI's keep-alive `ping`, are ignored by default.

### F5. How `LocalRuntime` shows a failed run (Requirements 8.2, 8.7)

- `@assistant-ui/core/dist/runtimes/local/local-thread-runtime-core.js`, lines 1000 to 1016: when the adapter's `run` throws anything other than an abort, the assistant message gets `status: { type: "incomplete", reason: "error", error: toAssistantError(e) }`, and the error is thrown on; the `finally` (line 1017) ends the run, so the composer takes the next question.
- `types/error.js`, lines 39 to 44: an `Error` becomes `{ code: "unknown", message: error.message }`.
- `store/primitive-predicates.js`, lines 29 to 35: `messageErrorText` returns that `message`; `ErrorPrimitive.Message` (`@assistant-ui/react/dist/primitives/error/ErrorMessage.js`, lines 21 to 23) shows it.
- The Thread's `MessageError` (`thread.aui.tsx`, lines 217 to 225, used at line 283) draws it in the theme's `destructive` colours. The page needs no change to show a failure in the chat: the server client throws `new Error(<short message>)`.
- The error thrown on reaches the composer's send; the browser's console may show it as an unhandled rejection. The browser check records what the console shows.

### F6. Vite's proxy when the server is down (Requirement 8.1)

`vite/dist/node/chunks/node.js` of Vite 8.4.1, line 21288: on a proxy error, `if (!res.headersSent && !res.writableEnded) res.writeHead(502, { "Content-Type": "text/plain" }).end();`, after logging "http proxy error". A stopped server is therefore an error status, 502, to the page; once the headers are sent, an error only ends the response, which the page reads as a lost connection or a stream closed without the answer.

### F7. Keeping `uv run pytest` from importing the server's tests (Requirement 11.5)

pytest's `--ignore` keeps a path out of the collection, so its modules are never imported. Run on 2026-12-07: `uv run pytest -p no:cacheprovider --collect-only -q --ignore=tests/query tests/query` collected "176/180 tests (4 deselected)": a path given on the command line is collected even when `--ignore` names it. So `--ignore=tests/server` in `addopts` keeps `uv run pytest` from importing the server's tests, and `uv run pytest tests/server` still runs them.

### F8. uv and the extra (Requirements 11.6, 11.7)

`uv sync --help`: "`--inexact` Do not remove extraneous packages present in the environment", so `uv sync` removes what the command does not ask for, the extra included. `uv run --help`: "`--exact` Perform an exact sync, removing extraneous packages" and "`--no-sync` Avoid syncing the virtual environment". `make dev-backend` and `make test-backend` run with `--no-sync`, so they install nothing; `make setup`'s `uv sync` removes the extra.

### F9. The page cannot send a refusal (Requirement 14.2)

`@assistant-ui/core/dist/runtime/base/base-composer-runtime-core.js`, line 40: `return !this.text.trim() && !this.sendableAttachments.length;`, so a blank question is never sent, and the access-level selector offers only `employee` and `manager`. A refusal cannot come from the page; under decision `failure-check` B, the server's tests check it.

### F10. The request check and the settings (Requirements 1.3, 3)

`check_query_request` (`query_request.py`, lines 74 to 99) takes a mapping and `Access`, and returns `QueryRequest` with `request_id`, `question` as received, `access_level`, `groups`, `recency_range` and `parameters`. `load_settings()` (`settings.py`, lines 266 to 271) finds `settings.toml` upward from the current folder and reads no `.env`; `check_access_settings` refuses an `[access]` group that is not an audience. The command `query` calls both before anything else (`query/main.py`, lines 128 to 129); the server does the same when it starts.

## Decisions

### Answered with the requirements

- `request-check` A: the schema, then `check_query_request` with `[access]`.
- `failed-run-line` B: "Run N failed", the number only.
- `backend-install` C: `make backend-setup` installs the extra; `make dev-backend` and `make test-backend` stop without it.
- `failure-before-start` A: a failure before the server's start adds no run to the log.
- `lab-research`: the design does not read `crew-sdk-chat-lab`.
- The engineer's rules: the page passes on the events as they come; three causes of failure; `uv run pytest` does not import the server's tests.

### Answered: `fastapi-extra`, the form of the extra (Requirements 10.1, 10.2)

- **A (recommended):** `fastapi[standard-no-fastapi-cloud-cli]`. It brings everything this stage uses: `fastapi dev`, Uvicorn and HTTPX. It leaves out FastAPI Cloud's deploy command and the six packages it brings, `sentry-sdk` among them (F2), by the brief's principle "No library and no layer before a stage needs it". `docs/UI_BRIEF.md`, section 4.4, names `fastapi[standard]`; the build reports that line with a proposed wording.
- **B:** `fastapi[standard]`, as section 4.4 names it, with FastAPI Cloud's command and its packages.

**Answered A by the engineer.**

### Answered: `event-name`, where an event carries its name (Requirements 4.5, 4.6, 7.2)

- **A (recommended):** in its JSON payload, the field `type`, a literal per event model; the stream has no SSE `event:` field. The path operation yields the models themselves, so FastAPI validates, documents and serializes them from the return type `AsyncIterable[QueryStreamEvent]` (F1), and `/openapi.json` shows each event's schema. assistant-ui's example names its events the same way (F3).
- **B:** in the SSE `event:` field, by yielding `ServerSentEvent(event=<name>, data=<model>)`; the payloads have no `type`. The return type is then `AsyncIterable[ServerSentEvent]`, and whether `/openapi.json` still shows the payloads' schemas is not documented on the page read; the schemas module's docstring would be their only description.

**Answered A by the engineer.**

### Answered: `server-address`, the owner of `127.0.0.1:9300` (Requirements 1.4, 11.1, 11.4)

Both `make dev-backend` (where the server listens) and `vite.config.ts` (where the proxy sends `/api`) need the address. The project rule is one owner per concept.

- **A (recommended):** two places, each naming the other. The `Makefile` holds `BACKEND_HOST := 127.0.0.1` and `BACKEND_PORT := 9300`, used by `make dev-backend`; `vite.config.ts` holds the proxy target `http://127.0.0.1:9300`. A comment beside each names the other, and the check V12 sends a request through the proxy to show that they agree. Vite's own address, `127.0.0.1:5173`, already lives only in `vite.config.ts`.
- **B:** the `Makefile` owns it and passes it to Vite in an environment variable, `NOVAOPS_SERVER_ORIGIN`, which `vite.config.ts` reads and without which it stops. One owner; but `npm --prefix src/ui run dev`, without `make`, then fails, and the page's configuration depends on the `Makefile`.

**Answered A by the engineer.**

### Answered: `failure-check`, how the browser check sees each cause of failure (Requirements 8, 14.2)

The real server can show two causes in the browser: stopped before a question (Vite's 502, F6), and stopped during a run. It never sends a refusal to the page (F9) and never fails a sample run, so the error event cannot be seen with it.

- **A (recommended):** a scripted stand-in for the server, used by the browser check only. A Node script in the session's scratch folder, outside the repository, with Node's own `http` module and no package, listens on `127.0.0.1:9300` while `make dev-backend` is stopped. It answers the questions in turn: a 422 with `{"detail": "access denied: access level 'guest' is not one of employee, manager"}`; a stream with the start, the note, one stage and an error event; a stream with the start and the note that then closes; a stream with the start whose connection is then destroyed. The engineer sends one question for each and reports what the chat and the log show. Nothing is added to the project; the server's tests check the real server's refusals and error event (V3, V4).
- **B:** the browser check covers only what the real server can show: the server stopped before a question and stopped during a run. The refusal and the error event are checked by the server's tests only, and the page's handling of them is read from the code.
- **C:** a switch in the server's code, such as an environment variable that makes the sample run fail after its start. It shows the error event with the real server, but adds code that exists only to fail.

**Answered B by the engineer.** The browser check has two failure lines, the server stopped before a question and stopped during a run (V20, lines 9 and 10). The server's tests check the refusals and the error event (V3, V4); the server client's paths for a refusal body and an error event are quoted from its code and read against Requirement 8 (V22).

### Settled in this design

Private choices within the requirements; the engineer may reopen any:

1. **The request is read in a dependency, not as a body parameter.** `checked_query_request` reads the body with `QueryRequestBody.model_validate_json` and then calls `check_query_request`. A body parameter would let FastAPI refuse a request with its own list of errors, in a second form beside ours (3.5). The request schema reaches `/openapi.json` through the operation's `openapi_extra`, from `QueryRequestBody.model_json_schema()`, the same model.
2. **Every refusal is 422 with `{"detail": "<line>"}`,** raised as FastAPI's `HTTPException` in the dependency, before the response starts. 422 because the request is understood and not served; not 401 or 403, because the access level is no identity (3.6). `QueryRefusal` documents the body in `/openapi.json`.
3. **The settings are read once, when the server starts,** in the application's lifespan: `load_settings()`, then `check_access_settings`, kept in `app.state.settings`. A broken `settings.toml` stops the start. `GET /health` reads nothing.
4. **The boundary is an abstract class,** `QueryExecution`, as the project's strategies are (`RerankingStrategy(ABC)`). Its one method, `run(query_request)`, is an async iterator of the run's events. Its dependency, `query_execution()`, returns `SampleQueryExecution()`; the tests replace it through `app.dependency_overrides`. The execution yields the schema's event models; the transport only frames them and turns an exception into the error event. A separate set of run types would copy the event schemas (rule 2).
5. **The waits** are `await sleep(duration_ms / 1000)` from `asyncio`, imported by name, so the tests replace `sample_query_execution.sleep` and record the waits without waiting.
6. **The answer's first line:** "**Demonstration answer:** the server wrote it from sample data; no RAG pipeline ran. Access level: `<level>`. Question: <question>", the question as `literalMarkdown` writes it today, ported to Python.
7. **The short errors of the chat:** a refusal shows its `detail`; another error status, "The server could not answer (HTTP <status>)."; an error event, its `message`, which the server sets to "The run failed on the server."; a lost connection, "The connection to the server was lost."; a stream that closes without the answer, "The server closed the stream before the answer."
8. **The failure line** reads "Run N failed" in `text-destructive`, the theme's `--destructive` (`#db3b3b`, `intellij-light-theme.css`, line 26), where the end line is `text-muted-foreground`.
9. **The live-server test** runs Uvicorn in a thread on a free loopback port and reads the stream with HTTPX, recording when each event arrives.

## The files

### `pyproject.toml` (changed)

```toml
[project.optional-dependencies]
server = ["fastapi[standard-no-fastapi-cloud-cli]>=0.165.2"]  # decision fastapi-extra A

[tool.fastapi]
entrypoint = "rag_advanced.server.main:app"

[tool.pytest.ini_options]
# … testpaths, pythonpath and markers unchanged …
addopts = '-m "not integration and not weaviate" --ignore=tests/server'
```

`uv lock` writes `uv.lock`; `dependencies` and `[dependency-groups]` do not change.

### `Makefile` (changed; decision `backend-install` C)

The head comment gains:

```text
#   make backend-setup   install the server's packages, the extra server of pyproject.toml
#   make dev-backend     start the server at http://127.0.0.1:9300, reloading on a change
#   make test-backend    run the server's tests, which uv run pytest leaves out
#
# A later uv sync without --extra server, such as the one of make setup, removes the
# server's packages; run make backend-setup again.
```

and a section of its own:

```make
# The server in src/rag_advanced/server/. Only backend-setup installs the extra server;
# dev-backend and test-backend install nothing and stop when it is missing.
# The address is also the proxy target of src/ui/vite.config.ts (decision server-address A).
BACKEND_HOST := 127.0.0.1
BACKEND_PORT := 9300

.PHONY: backend-setup backend-installed dev-backend test-backend

backend-setup:
	uv sync --extra server

backend-installed:
	@uv run --no-sync python -c 'import fastapi, uvicorn, httpx' 2>/dev/null || { echo "The server's packages are not installed: run make backend-setup." >&2; exit 1; }

dev-backend: backend-installed
	uv run --no-sync fastapi dev --host $(BACKEND_HOST) --port $(BACKEND_PORT)

test-backend: backend-installed
	uv run --no-sync pytest tests/server
```

`fastapi dev` finds the app through `[tool.fastapi]`; Uvicorn exits with an error when the port is taken (11.4).

### `src/rag_advanced/server/` (new)

```text
src/rag_advanced/server/
├── __init__.py
├── main.py                       the app, its lifespan, GET /health, the query router
└── query/
    ├── __init__.py
    ├── schemas.py                the HTTP/SSE contract: its documentation and its models
    ├── router.py                 POST /api/query: the checked request, the execution, the stream
    ├── query_execution.py        QueryExecution, the boundary
    └── sample_query_execution.py SampleQueryExecution and SAMPLE_RUN
```

`docs/UI_BRIEF.md`, section 4.3, names `main.py`, `router.py` and `schemas.py`; the two modules of the boundary are added, one per public class, by the project's rule for modules. The build reports the brief's tree with a proposed wording.

#### `server/query/schemas.py`

The module's docstring is the documentation of the contract (12.2):

```text
The HTTP/SSE contract of the server, its one owner.

POST /api/query takes a JSON object, QueryRequestBody: question and access_level, both texts,
and no other field. A refused request gets status 422 and QueryRefusal, {"detail": "<line>"},
before any event: the line of the schema, or of check_query_request of the query application.

An accepted request gets one response of type text/event-stream. Each event is one SSE
message whose data is one JSON object; its field type names it:

  start   question, access_level   the request as the server received it; always first
  note    text                     a line about the run, shown below its start
  stage   name, duration_ms        a step of the pipeline, sent when it ends
  answer  text, sources            the whole cited answer; ends a successful run
  error   message                  a short message; ends a failed run

A stream sends start, then note, then one stage per step in the pipeline's order, then
answer. Its last event is answer or error, and the server ends the response after it. An
error may come after any event, the start included, or before the start. The server
writes nothing else: no traceback, no path, no setting.
```

The models, Pydantic v2:

```python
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
```

`QueryRunEvent` is what an execution yields; `QueryStreamEvent` adds the error, which only the transport writes. The event is named `stage`, as `docs/UI_BRIEF.md`, section 4.2, names it; the frontend's report keeps its name, `step`.

#### `server/query/query_execution.py`

```python
class QueryExecution(ABC):
    """Runs one checked request and reports its run as events.

    The router passes each accepted request to one query execution and streams what it
    yields. In UI stage 5 the execution is the sample run. In UI stage 6 the query pipeline
    takes the sample run's place behind QueryExecution, and the events and the page do not
    change.
    """

    @abstractmethod
    def run(self, query_request: QueryRequest) -> AsyncIterator[QueryRunEvent]:
        """Yield the run's events in order: the start, the note, each stage as it ends, the answer.

        Raise when the run fails; the router turns the exception into the error event.
        """
```

#### `server/query/sample_query_execution.py`

```python
"""The sample run of the server: the run of UI stage 4, played from SAMPLE_RUN, its one record.

No model, no Weaviate and no pipeline: it reports the request's start, the note, each stage
after a wait as long as its duration, then the sample answer. In UI stage 6 the query
pipeline takes the sample run's place behind QueryExecution, and the events and the page do
not change.
"""


@dataclass(frozen=True)
class SampleRun:
    note: str
    stages: tuple[StageEvent, ...]
    answer_body: str
    answer_sources: tuple[str, ...]


SAMPLE_RUN = SampleRun(
    note="Demonstration run: the steps and their durations are a sample; no pipeline ran.",
    stages=(
        StageEvent(name="query-embedding", duration_ms=400),
        StageEvent(name="subject-planning", duration_ms=300),
        StageEvent(name="retrieval", duration_ms=500),
        StageEvent(name="reranking", duration_ms=900),
        StageEvent(name="answering", duration_ms=1400),
        StageEvent(name="citation", duration_ms=300),
    ),
    answer_body="\n".join(
        (
            "A real answer states each fact with the document it came from, as this sample does.",
            "",
            "**Severance** follows a formula [handbook/severance.md]:",
            "",
            "- 4 weeks of base pay [handbook/severance.md];",
            "- 2 more weeks for each completed year of service [handbook/severance.md];",
            "- at most 16 weeks in total [handbook/severance.md].",
            "",
            "How a promotion is decided is described in the career guide [handbook/making-a-career.md].",
        )
    ),
    answer_sources=("handbook/severance.md", "handbook/making-a-career.md"),
)
```

These are the values of `SAMPLE_RUN` in `src/ui/src/query/query-stand-in.ts` at commit `a977245`, lines 15 to 35, quoted unchanged (5.3, 5.4). `SampleQueryExecution.run` yields `StartEvent(question=query_request.question, access_level=query_request.access_level)`, `NoteEvent(text=SAMPLE_RUN.note)`, then for each stage `await sleep(stage.duration_ms / 1000)` and the stage, then `AnswerEvent(text=f"{demonstration_line(query_request)}\n\n{SAMPLE_RUN.answer_body}", sources=list(SAMPLE_RUN.answer_sources))`. `demonstration_line` writes the first line of "Settled" item 6; the question goes through `literal_markdown`: `" ".join(text.split())`, then every character of `[!-/:-@\[-`{-~]` escaped with a backslash, the rule of `literalMarkdown`.

#### `server/query/router.py`

```python
"""POST /api/query: the checked request, its query execution, and the stream of its run.

The transport only: it checks the request before any event, passes it to the query
execution of query_execution(), and writes each event the execution yields as one SSE
message. An exception of the execution becomes the error event, and the exception goes to
the server's log only. In UI stage 6 the query pipeline takes the sample run's place behind
QueryExecution, and the events and the page do not change.
"""

router = APIRouter(prefix="/api")
RUN_FAILED_MESSAGE = "The run failed on the server."


def query_execution() -> QueryExecution:
    """The query execution of the server: the sample run."""
    return SampleQueryExecution()


async def checked_query_request(request: Request) -> QueryRequest:
    """The request checked by QueryRequestBody, then by check_query_request; HTTPException 422 if refused."""
    try:
        body = QueryRequestBody.model_validate_json(await request.body())
        return check_query_request(body.model_dump(), request.app.state.settings.access)
    except ValidationError as error:
        raise HTTPException(status_code=422, detail=_schema_refusal_line(error)) from None
    except RequestRefusedError as error:
        raise HTTPException(status_code=422, detail=str(error)) from None


@router.post(
    "/query",
    response_class=EventSourceResponse,
    responses={422: {"model": QueryRefusal, "description": "The request is refused before any event."}},
    openapi_extra={"requestBody": {"required": True, "content": {"application/json": {"schema": QueryRequestBody.model_json_schema()}}}},
)
async def stream_query(
    query_request: Annotated[QueryRequest, Depends(checked_query_request)],
    execution: Annotated[QueryExecution, Depends(query_execution)],
) -> AsyncIterable[QueryStreamEvent]:
    try:
        async for event in execution.run(query_request):
            yield event
    except Exception:
        _logger.exception("The run of request %s failed", query_request.request_id)
        yield ErrorEvent(message=RUN_FAILED_MESSAGE)
```

`_schema_refusal_line` writes one line from the first error of the schema: "invalid request: the body is not a JSON object" (`json_invalid`, `model_type`); "invalid request: field '<name>' is missing" (`missing`); "invalid request: field '<name>' is not allowed; the fields are question, access_level" (`extra_forbidden`, the names from `QueryRequestBody.model_fields`); "invalid request: '<name>' must be a text" (any other).

#### `server/main.py`

```python
"""The FastAPI application of the server, started by make dev-backend at 127.0.0.1:9300.

Its lifespan reads settings.toml once, as the command query does, and keeps it in
app.state.settings; it reads no .env, opens no Weaviate connection and creates no OpenAI
client. GET /health says that the HTTP server works; POST /api/query is query/router.py.
OpenAPI is at /openapi.json and Swagger UI at /docs.
"""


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
```

### `tests/server/` (new)

No `__init__.py`; each file name is unique in the project. Every test runs with no `OPENAI_API_KEY` (`monkeypatch.delenv`); the app reads the repository's `settings.toml`, as `tests/query/` does.

- `tests/server/test_server_main.py`: `test_server_main_health_returns_ok`; `test_server_main_openapi_documents_both_endpoints_and_the_schemas` (`/health`, `/api/query`, `QueryRequestBody`, `QueryRefusal` and the five events); `test_server_main_docs_returns_swagger_ui`; `test_server_main_answers_without_an_openai_key`.
- `tests/server/query/test_sample_query_execution.py`: `test_sample_query_execution_run_yields_the_sample_run_in_order` (the nine events, their payloads and the answer's body and sources); `test_sample_query_execution_run_waits_each_duration_before_its_stage` (the recorded waits, 0.4, 0.3, 0.5, 0.9, 1.4 and 0.3 seconds, each before its stage); `test_sample_query_execution_run_writes_the_question_as_typed_in_the_first_line`; `test_sample_query_execution_run_yields_the_same_run_for_the_same_request`.
- `tests/server/query/test_query_router.py`: `test_query_router_streams_the_sample_run_for_each_access_level`; `test_query_router_refuses_a_request_before_any_event` (parametrized: not JSON, not an object, a missing field, another field, a value that is not a text, an unknown access level, a blank question; each 422, `application/json`, its line); `test_query_router_ends_a_failed_run_with_an_error_event` (a `FailingQueryExecution` that raises after its start, through `app.dependency_overrides`: start, then the error, last, with the fixed message and no part of the exception); `test_query_router_sends_only_the_error_when_the_run_fails_before_its_start`; `test_query_router_answers_requests_in_a_row_independently`; `test_query_router_delivers_each_stage_as_it_ends_through_a_running_server`, the live test of 4.3: Uvicorn on a free port of `127.0.0.1`, the stream read with HTTPX, each event's arrival recorded with `time.monotonic()`. It passes when every stage arrives at least its duration less 50 ms after the event before it, and the answer at least 3.7 seconds after the start.

### `src/ui/vite.config.ts` (changed)

```ts
  server: {
    host: '127.0.0.1',
    port: 5173,
    strictPort: true,
    // The server of make dev-backend (Makefile, BACKEND_HOST and BACKEND_PORT; decision server-address A).
    proxy: { '/api': 'http://127.0.0.1:9300' },
  },
```

### `src/ui/package.json` and `package-lock.json` (changed)

`npm --prefix src/ui install eventsource-parser@4.1.3`, exact by `.npmrc`'s `save-exact=true`.

### `src/ui/src/query/query-contract.ts` (changed)

`QueryRunReport` gains `| { readonly kind: 'failure' }`, "the run failed after its start", and the head comment names the server, not the stand-in: "The server answers it from UI stage 5, through query/query-server-client.ts." `QueryStep` and the other reports do not change.

### `src/ui/src/query/query-server-client.ts` (new; the server client)

```ts
/**
 * The server client: sends one question to POST /api/query and passes the run's events on
 * as they arrive, without checking their content or order. start, note and stage become
 * the run's reports; answer becomes the end report, then the answer it returns. It is the
 * one module of the page that knows the server's events (server/query/schemas.py). A
 * failure (an error status, an error event, a lost connection, a stream closed without
 * the answer) reports the run's failure when its start was passed on, then throws a short
 * message for the chat. Only runtime/query-runtime-provider.tsx imports this module.
 */
import { createParser } from 'eventsource-parser'
import type { AccessLevel, QueryAnswer, QueryRequest, QueryRunReportListener } from './query-contract'

const QUERY_URL = '/api/query'

/** The events of server/query/schemas.py, by their field type. */
type QueryServerEvent =
  | { type: 'start'; question: string; access_level: AccessLevel }
  | { type: 'note'; text: string }
  | { type: 'stage'; name: string; duration_ms: number }
  | { type: 'answer'; text: string; sources: string[] }
  | { type: 'error'; message: string }

export async function answerQuery(
  request: QueryRequest,
  runReportListener: QueryRunReportListener,
): Promise<QueryAnswer> {
  let started = false
  const fail = (message: string): never => {
    if (started) runReportListener({ kind: 'failure' })
    throw new Error(message)
  }

  let response: Response
  try {
    response = await fetch(QUERY_URL, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Accept: 'text/event-stream' },
      body: JSON.stringify({ question: request.question, access_level: request.accessLevel }),
    })
  } catch {
    return fail(LOST_CONNECTION)
  }
  if (!response.ok || response.body === null) return fail(await errorStatusMessage(response))

  let answer: QueryAnswer | null = null
  let serverError: string | null = null
  const parser = createParser({
    onEvent(message) {
      const event = parsedEvent(message.data)
      switch (event?.type) {
        case 'start':
          started = true
          runReportListener({ kind: 'start', accessLevel: event.access_level, question: event.question })
          break
        case 'note':
          runReportListener({ kind: 'note', text: event.text })
          break
        case 'stage':
          runReportListener({ kind: 'step', step: { name: event.name, durationMs: event.duration_ms } })
          break
        case 'answer':
          runReportListener({ kind: 'end' })
          answer = { text: event.text, sources: event.sources }
          break
        case 'error':
          serverError = event.message
          break
      }
    },
  })

  const reader = response.body.getReader()
  const decoder = new TextDecoder()
  try {
    while (answer === null && serverError === null) {
      const { done, value } = await reader.read()
      if (done) break
      parser.feed(decoder.decode(value, { stream: true }))
    }
  } catch {
    return fail(LOST_CONNECTION)
  } finally {
    void reader.cancel().catch(() => {})
  }
  if (answer !== null) return answer
  return fail(serverError ?? CLOSED_WITHOUT_ANSWER)
}
```

`parsedEvent` returns `JSON.parse(data)` as `QueryServerEvent`, or `null` when the data is not JSON. `errorStatusMessage` returns the `detail` of a JSON body when it is a text, and "The server could not answer (HTTP <status>)." otherwise. `LOST_CONNECTION` and `CLOSED_WITHOUT_ANSWER` are the texts of "Settled" item 7. The reading follows F3: `getReader`, `TextDecoder` with `stream: true`, `parser.feed`. The final version may differ in form, not in behavior.

### `src/ui/src/query/query-stand-in.ts` (deleted)

Deleted once the page answers through the server (7.6).

### `src/ui/src/runtime/query-runtime-provider.tsx` (changed; the runtime module)

The import of `answerQuery` changes from `@/query/query-stand-in` to `@/query/query-server-client`; `run` and `answerParts` do not change. The head comment says that the adapter passes the question and access level to the server client, that the server's events reach the stage log's `dispatch`, and that a failure reaches the chat as the error of the message. It no longer says what UI stage 5 replaces. For UI stage 6 it states the result only: the query pipeline takes the sample run's place behind `QueryExecution`, and the events and the page do not change.

### `src/ui/src/runtime/stage-log-state.ts` (changed)

`StageLogRun.ended: boolean` becomes `end: StageLogRunEnd | null`, with `type StageLogRunEnd = 'ended' | 'failed'`. The report `end` sets `'ended'`; the report `failure` sets `'failed'`. `runLineCount` counts 1 for an end of either kind. The head comment says the reports come from the server client.

### `src/ui/src/components/stage-log.tsx` (changed)

The end line becomes:

```tsx
{run.end === 'ended' ? <p className="text-muted-foreground">Run {run.number} ended</p> : null}
{run.end === 'failed' ? <p className="text-destructive">Run {run.number} failed</p> : null}
```

No other line of the component changes.

### `docs/PROJECT_MAP.md` (changed)

- The tree: `src/rag_advanced/server/` with its five modules and `query/`; `tests/server/` with `query/`; `src/ui/src/query/query-server-client.ts` in place of `query-stand-in.ts`; `docs/ui-stages/ui-stage-5-server-with-sample-data.md`.
- New rows: `src/rag_advanced/server/` (the FastAPI server: the app, `GET /health`, `POST /api/query`, the contract in `query/schemas.py`, the boundary `QueryExecution` with the sample run `SampleQueryExecution`; started by `make dev-backend`; in UI stage 6 the query pipeline takes the sample run's place behind `QueryExecution`, and the events and the page do not change) and `tests/server/` (the server's tests, left out of `uv run pytest`, run by `make test-backend`, among them the live test of the stream).
- Changed rows: the `Makefile` (`backend-setup`, `dev-backend`, `test-backend`); `pyproject.toml` (the extra `server`, `[tool.fastapi]`, the `--ignore` of the server's tests); `src/ui/` (the chat and the stage log on the server, through the Vite proxy); `src/ui/src/query/` (the contract with its failure report; the server client); `src/ui/src/runtime/` (the server client in the stand-in's place; the run's end of either kind); `src/ui/src/components/` (the failure line); `tests/` (its `server/` folder).

### `README.md` (changed)

- "Development", the prerequisites: the server needs no Weaviate and no key in this stage.
- The table: new rows for `make backend-setup` (with "a later `uv sync` without the extra, such as `make setup`'s, removes it"), `make dev-backend` (the address, the reload, Swagger UI at `http://127.0.0.1:9300/docs`) and `make test-backend`. The row of `make dev` says that the page answers through the server of `make dev-backend`, started in a terminal of its own, and no longer that it needs no Python.
- One paragraph after the table: the two terminals, the contract's owner `src/rag_advanced/server/query/schemas.py`, and that the server plays a sample run and calls no model in this stage.

## The order of the build

1. Record the starting point: `git rev-parse HEAD`, the base of the change set; `uv run pytest` counts; `git status --porcelain`; the output of `make build`.
2. `pyproject.toml`: the extra, `[tool.fastapi]`, the `--ignore`; `uv lock`. The `Makefile`'s new targets; `make dev-backend` and `make test-backend` before the extra is installed (V11); `make backend-setup`; `uv run --no-sync fastapi dev --help`, which must list `--host` and `--port`; `uv run pytest`, which must give the counts of step 1.
3. The server, test first: `schemas.py`, `query_execution.py`, `sample_query_execution.py` with its tests; `router.py` and `main.py` with theirs; the live test. `make test-backend`.
4. `make dev-backend` in the background; V9 to V11.
5. The frontend: `npm install eventsource-parser@4.1.3`; `vite.config.ts`; the contract; the server client; the runtime module; the log's state and component; `make build`.
6. With both servers running, the stream through the proxy (V12); then the stand-in deleted and `make build` again.
7. The searches of the verification plan; the check of the cap (V18).
8. `docs/PROJECT_MAP.md` and `README.md`.
9. The change set, `uv run pytest`, `make test-backend`, `make build`.
10. The engineer's browser check (V20).
11. The report.

## Verification plan

| Id | Check | Expected | Requirements |
| --- | --- | --- | --- |
| V1 | `make test-backend` | exit 0; the count quoted | 11.5, Done when 17 |
| V2 | the tests of the sample run (`test_sample_query_execution.py`) | the nine events, the waits before their stages, the first line, the same run twice | 5.1 to 5.6 |
| V3 | the refusal tests | each 422 with `{"detail": "<line>"}`, no `text/event-stream`; the lines of `check_query_request` for an unknown access level and a blank question | 3.2 to 3.5, 3.7 |
| V4 | the tests of a failing execution | the error event last, its fixed message, no text of the exception; before the start, the error alone | 4.2, 6.3, 8.4, 8.8 |
| V5 | the live test | each stage at least its duration less 50 ms after the event before it; the answer at least 3.7 s after the start | 4.3, 5.2, Done when 8 |
| V6 | `uv run pytest` before and after; `uv run pytest --collect-only -q` with the extra installed | the counts of step 1; no test of `tests/server/` listed | 11.5, 13.4, Done when 19 |
| V7 | a search of `src/rag_advanced/server/` for `load_secrets`, `OpenAI`, `openai`, `weaviate`, `WeaviateDatabase`, `create_query_pipeline`, `CORSMiddleware`, `Access-Control` | none | 1.3, 1.6, 5.8, 6.5, Done when 20 |
| V8 | a search of `src/rag_advanced/server/query/router.py` for the step names, `sleep`, `SAMPLE_RUN`; of the server for the note and the body outside `sample_query_execution.py` | none | 5.7, 6.2 |
| V9 | `make dev-backend` in the background; `lsof -nP -iTCP:9300 -sTCP:LISTEN`; `curl -i http://127.0.0.1:9300/health` | `127.0.0.1:9300` only; 200 and `{"status":"ok"}` | 1.4, 2, 11.4, Done when 1, 2 |
| V10 | `curl -s http://127.0.0.1:9300/openapi.json`; `curl -s http://127.0.0.1:9300/docs` | both paths, the request, the refusal and the five events; Swagger UI's page | 1.5, Done when 3 |
| V11 | `make dev-backend` and `make test-backend` before `make backend-setup` (step 2); a second `make dev-backend` while the first runs (step 4) | before: each exits with a code other than 0, prints "The server's packages are not installed: run make backend-setup." and installs nothing (`uv pip list` unchanged); the second: exits with an error on the taken port | 11.4, 11.6, Done when 1 |
| V12 | `make dev` in the background; `lsof -nP -iTCP:5173 -sTCP:LISTEN`; a script in the session's scratch folder, run with `uv run --no-sync python <path>`, that reads `http://127.0.0.1:5173/api/query` with HTTPX and prints each event with its arrival time; after it, `lsof -nP -a -p <server pid> -iTCP` | `127.0.0.1:5173`; the nine events through the proxy, the stages apart in time as in V5; no connection to ports 8080 or 50051 | 1.3, 11.1, 11.2, Done when 4, 5, 8, 20 |
| V13 | `make build`; `npm ls --all` | exit 0; the chunk-size warning recorded, not fixed | 10.3, 11.3, Done when 18 |
| V14 | a search of `src/ui/src/` for `query-stand-in`, the six step names, `Demonstration run`, `Severance`, `handbook/`, `setTimeout`, `setInterval` | the supplied `hooks/use-copy-to-clipboard.ts`'s `setTimeout` only | 5.7, 7.6, Done when 15 |
| V15 | a search of `src/ui/src/` for `fetch(`, `EventSource`, `WebSocket`, `sendBeacon`, `http://`, `https://`; for imports of `query-server-client` | one `fetch(` in `query/query-server-client.ts`, to `/api/query`; imported by the runtime module only | 7.1, 7.3, 7.7 |
| V16 | the diffs of `components/stage-log.tsx`, `runtime/stage-log-state.ts`, `query/query-contract.ts` and the runtime module | only the failure, the import and the comments | 9.2 to 9.4 |
| V17 | a search of the modules of this stage for colour literals and Tailwind palette classes | none | 9.3 |
| V18 | the check of the cap of UI stage 4 (its decision `line-cap-check` A), run again: a script in the session's scratch folder feeds `stageLogReducer` 60 runs, every third of them failed after its second step | after every report, at most 500 lines; whole runs only; numbers counted by starts; a failed run's line counted once | 8.5, 9.1, 9.4, Done when 12 |
| V19 | `git status --porcelain` against step 1 | the change set of 13.1, apart from the untracked files of step 1; no generated file | 11.8, 13 |
| V20 | the engineer's browser check, below | each line as the engineer reports it | 14.2 |
| V21 | `docs/PROJECT_MAP.md`, `README.md`, the contract's docstring and the head comments quoted | as "The files" give them | 12, Done when 21 |
| V22 | the server client's paths for an error status with a refusal body and for an error event, quoted from `query/query-server-client.ts` and read against Requirement 8 (decision `failure-check` B) | a 422 shows its `detail` and reports no failure to the log, since no start was passed on; an error event after the start reports the failure, then throws its `message`; neither is retried, and no sample answer is returned | 8.1 to 8.3, 8.6, Done when 13, 14 |

### The engineer's browser check (V20)

The build starts `make dev-backend` and `make dev`, sends these lines as they are, and records the engineer's words for each. Lines 9 and 10 are the failures the real server can show (decision `failure-check` B).

1. The page opens with the heading, the chat and the empty stage log, as in UI stage 4 (Done when 4).
2. A question sent as `employee`: the running indicator stays; the log shows `Run 1 · employee · ` and the question as typed, then the note "Demonstration run: the steps and their durations are a sample; no pipeline ran." (Done when 6).
3. The six rows appear one after another, `query-embedding` 0.4 s to `citation` 0.3 s (Done when 7, 8).
4. Then `Run 1 ended`, and the answer whole, its first line "Demonstration answer: the server wrote it from sample data; no RAG pipeline ran." with the access level and the question, its sources list below (Done when 9, 10).
5. The network panel: one `POST /api/query` to `127.0.0.1:5173` per question, and no request elsewhere (Done when 5).
6. Three questions, with both access levels: each answered once, in order; runs 1 to 3 below one another; the send button and Enter do nothing during a run (Done when 11).
7. The access level changed during a run: that run's start line and answer keep the level it was sent with.
8. A reload empties the conversation and the log; the next run is `Run 1`.
9. `make dev-backend` stopped by the build, then a question: the chat shows "The server could not answer (HTTP 502)."; no run is added; the composer takes the next question (Done when 13).
10. The engineer starts `make dev-backend` in a terminal of their own, sends a question, and stops the server with Ctrl+C while the rows appear; if the server waits for the open stream, a second Ctrl+C stops it. The run's rows stop, then `Run N failed` in red; no answer; the chat shows "The connection to the server was lost." or "The server closed the stream before the answer.", as Vite's proxy ends the response (F6); the composer takes the next question (Done when 13, 14).
11. `make dev-backend` started again, then a question: it is answered as in lines 2 to 4; every earlier message and run is still there.
12. The console: no error other than those of lines 9 and 10.

## Error handling: where the build stops

The build stops, reports and waits for the engineer when:

1. `uv lock` or `make backend-setup` fails, or resolves other versions of `fastapi` or `eventsource-parser` than F2 and F4 name.
2. `fastapi dev --help` lists no `--host` or `--port`.
3. `uv run pytest` gives other counts than step 1, before or after the server's tests exist.
4. A test of the server fails for a reason outside this stage's files, or the live test fails on timing twice in a row; the build reports the measured times and does not widen the tolerance.
5. `/openapi.json` does not show the request or the events' schemas.
6. `make build` fails, or `npm install` changes a package other than `eventsource-parser`.
7. A search of the verification plan finds what it must not, and the cause lies outside this stage's files.
8. The engineer reports a line of V20 as failed; the build reports the line and its cause and changes nothing until the engineer decides.

## Cost

No model call and no paid service. FastAPI and the packages of the extra come from PyPI, `eventsource-parser` from the public npm registry, at no charge. The extra resolves to 53 packages under decision `fastapi-extra` A, 59 under B, some of them already in `.venv/`; the size of `.venv/` and `src/ui/node_modules/` before and after is reported.
