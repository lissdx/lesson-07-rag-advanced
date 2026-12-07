# UI Stage 6 — Real Answers

## Context

Project: `lesson-07-rag-advanced`.

UI Stage 5 — Server with Sample Data is completed and accepted.

The FastAPI server streams a sample run over SSE through the Vite proxy. The transport is kept apart from the execution of a query: the router passes each checked request to a `QueryExecution` and writes what it yields as events. `SampleQueryExecution` is the only execution today.

The page passes the server's events on as they come. The Stage Log shows what a run reports: its start, an optional note, one row per completed step, and its end or its failure.

The next step is to answer questions with the real query pipeline.

## Objective

Put the real query pipeline behind `QueryExecution`, so that each question is answered by the pipeline and the Stage Log shows the steps that the run actually executed, with their measured durations.

The HTTP/SSE contract and the page's presentation of a run stay as UI Stage 5 left them.

## Principles of this stage

- **Nothing is hard-coded about the pipeline.** No list of step names, no order and no durations are written in the server or the page. The steps come from the run's trace: whatever processors the pipeline executed for this question, in the order they ended, with their measured durations.
- **Each layer keeps its owner.** The pipeline is built by the query application's own functions; the request is checked by its own check; the readiness of the project is checked by the command `doctor`, as before a run of the command `query`. The server repeats none of them.
- **The transport does not change.** The router, the events and the page receive the real run through the boundary of UI Stage 5.
- **Existing modules are extended rather than rewritten wherever that is possible.**

## Research

Investigate:

- How the command `query` builds and runs the pipeline for one question, and which of its parts can be shared with the server rather than copied.
- How yapypl's trace of one question can be observed while the run proceeds, through yapypl's documented tracing interface (its README: the call spans, their attributes, the `tracer_provider` of a pipeline), without reaching into its private modules.
- How the pipeline's handlers run (event loop or worker threads), and whether the server keeps answering other requests, `GET /health` among them, while a run proceeds.
- Which resources are costly to open (the OpenAI client, the Weaviate connections, the collection checks), and how they are opened once when the server starts and closed when it stops.
- The timeouts that already exist in the OpenAI SDK, the Weaviate client and yapypl, and what a run does when an external call stops answering. No timeout or cancellation of our own is to be designed unless this research shows that a run can hang with no end.
- What happens to a run when the page goes away while it proceeds.
- Whether the OpenAI and Weaviate clients may be used by two runs at the same time (`docs/UI_BRIEF.md`, OQ-3).

## Expected User Experience

The user asks a question at an access level, as before.

The Stage Log shows the run: its start line with the access level and the question, then one row per step of the pipeline as each ends, with its measured duration, then the end line. No demonstration note.

The chat shows the pipeline's answer with its inline citations and the list of the cited sources below it. No demonstration line.

When the pipeline fails during a run, the chat says so and the Stage Log closes the run with "Run N failed", as in UI Stage 5.

## Requirements

### 1. The pipeline execution

Introduce a query execution that runs the real query pipeline for one checked request, behind `QueryExecution`.

Each accepted request starts exactly one run of the pipeline, with that request's question and access level.

The pipeline and its strategies are built by the query application's existing functions, with the settings of `settings.toml`. The command `query` and the evaluation keep working as before.

### 2. Steps from the trace

Each processor of the pipeline that completes for the request is reported as one stage event, in the order the processors complete, with:

- its name, as its handler gives it to yapypl;
- its duration, as the trace measures the handler call.

The steps shown follow the pipeline that actually ran. A pipeline with another set of processors, such as the one with query rewriting turned on in `settings.toml`, is shown without a change to the server or the page.

Feeder and collector calls are not steps of the Stage Log.

The runs are taken to come from one chat, one at a time. Two runs that overlap, such as questions from two browser tabs, may mix their steps: a known limit (`docs/UI_BRIEF.md`, OQ-3), not solved in this stage.

### 3. The answer

The answer event carries the pipeline's answer text as the model wrote it, with its inline citations, and the cited sources as the query application determines them, in the order of first citation.

The run sends no demonstration note and the answer has no demonstration line.

### 4. Server resources

Costly resources are opened once, when the server starts, and closed when it stops. A run does not open its own connections.

`make dev-backend` first checks the project with the command `doctor`, for the chunk and the subject collections, as before a run of the command `query`: the OpenAI key, Weaviate and both collections. The server starts only when every check passes; otherwise `make dev-backend` stops with what `doctor` says, and the server does not start. The server makes no start checks of its own.

### 5. Failures

A run that fails after its start ends with the error event of UI Stage 5. The exception, with its details, goes to the server's console only.

The page needs no change to show it.

### 6. The sample execution

`SampleQueryExecution` and its sample data are removed. The server answers with the pipeline execution only. The server's tests use test doubles of their own.

### 7. Model calls and cost

Every real run calls OpenAI and costs money.

The automated tests of the server make no model call and need no OpenAI key and no running Weaviate: they run the pipeline execution with test doubles of its strategies or of its resources.

A test that calls the real API carries the marker `integration` and runs only on the engineer's word.

Any check of the build that makes a real run, in the terminal or in the browser, names its cost before it runs and runs only on the engineer's word.

### 8. Development and documentation

Preserve `make backend-setup`, `make dev-backend`, `make test-backend`, `make ui-setup`, `make dev` and `make build`.

Document how to run the page with real answers: Weaviate with its filled collections, the OpenAI key in `.env`, the server's extra, the server and the page, in the order they need.

Update `docs/PROJECT_MAP.md` to reflect the actual structure.

## Out of Scope

- What each step took and gave, and rows that open (UI Stage 7).
- The final screenshot and README (UI Stage 8).
- Request parameters other than the question and the access level.
- Unknown citations in the page.
- A timeout or cancellation of our own, unless the research above shows that a run can hang with no end.
- Overlapping runs: keeping their steps apart, and sharing the clients between them (OQ-3).
- LLM token streaming.
- Persistent conversation or Stage Log storage.
- Authentication and authorization.
- Production deployment.

## Acceptance Criteria — Done When

1. With Weaviate running, its collections filled and the OpenAI key in `.env`, `make dev-backend` starts the server with the real pipeline.
2. When a check of `doctor` fails, `make dev-backend` stops with what `doctor` says, and the server does not start.
3. A question asked in the page is answered by the real pipeline, with its inline citations and its cited sources.
4. The Stage Log shows the steps the run actually executed, one by one as they end, with their measured durations, and no demonstration note.
5. No step name, order or duration of the pipeline is written in the server or the page.
6. A pipeline with another set of processors is shown without a change to the server or the page, as a test of the server shows.
7. Overlapping runs, whose steps may mix, are reported as a known limit.
8. The server answers `GET /health` while a run proceeds.
9. Costly resources are opened once per server start.
10. A failed run ends with the error event; the chat shows the error and the Stage Log shows "Run N failed"; the details stay in the server's console.
11. The HTTP/SSE contract and the page's presentation of a successful run are unchanged.
12. `make test-backend` passes with no OpenAI key, no running Weaviate and no model call.
13. The existing Python regression tests pass, and the command `query` and the evaluation work as before.
14. TypeScript verification and `make build` succeed.
15. One real run in the browser, made on the engineer's word with its cost named beforehand, shows a real answer and its steps.
16. The way to run the page with real answers is documented.
17. `SampleQueryExecution` and its sample data are removed.
