# UI Stage 5 — Server with Sample Data

## Context

Project: `lesson-07-rag-advanced`.

UI Stage 4 — Stage Log on a Stand-in is completed and accepted.

The standalone frontend provides a working assistant-ui chat and a progressively populated Stage Log.

The assistant-ui LocalRuntime owns the chat messages. The Stage Log state is owned separately by QueryRuntimeProvider.

The browser-side stand-in produces one sample query run, reporting its start, demonstration note, completed steps and end before returning the complete cited answer.

The Stage Log retains numbered runs within its limit of 500 lines, dropping the oldest runs whole.

The next step is to move the sample query execution to a FastAPI server and connect the existing frontend to it through HTTP and Server-Sent Events.

## Objective

Introduce a working FastAPI server that reproduces the sample query run established in UI Stage 4.

Replace the browser-side stand-in with an HTTP/SSE integration.

Preserve the accepted chat and Stage Log behavior while making the server the authoritative source of query execution reports and answers.

The complete interaction must work without executing the real RAG pipeline.

## Research

Investigate:

- The accepted frontend runtime, query contract, Stage Log state and stand-in implementation.
- The existing query request contract and access-level validation.
- FastAPI's supported mechanisms for streaming SSE responses, request validation, OpenAPI and testing.
- The official assistant-ui `examples/with-react-router` implementation, specifically its SSE reading mechanism.
- The integration of `fetch` and `eventsource-parser` with the existing LocalRuntime and ChatModelAdapter.
- The development server, proxy and repository organization established in `crew-sdk-chat-lab`.
- The handling of rejected requests, failed runs, interrupted streams and their effect on the frontend query lifecycle.
- The verification of SSE event content, ordering and progressive delivery.

Present unresolved architectural decisions to the engineer.

## Target Architecture

The standalone frontend communicates with FastAPI through the Vite development proxy.

- Frontend: `127.0.0.1:5173`
- Backend: `127.0.0.1:9300`
- API prefix: `/api`
- Transport: HTTP with Server-Sent Events

The server lives under `src/rag_advanced/server/`, following the organization established in `docs/UI_BRIEF.md`:

- `main.py`: FastAPI application and health endpoint.
- `query/router.py`: query endpoint and streaming response.
- `query/schemas.py`: request and event schemas.

The server reproduces the sample query run using server-side demonstration data.

The frontend consumes the server's reports and final answer through its existing runtime integration boundary.

## Requirements

### 1. FastAPI Server

Introduce a FastAPI application as an additional entry point of the existing Python project.

FastAPI must be available through an optional project extra named `server`.

Use the established project tooling: Python, uv, Pydantic v2 and pytest.

The server must start without:

- An OpenAI API key.
- A running Weaviate instance.
- An initialized query pipeline.
- Kiro Crew.

Preserve the existing Python application, CLI commands and evaluation framework.

The server must expose its OpenAPI documentation and Swagger UI.

### 2. Health Endpoint

Implement:

`GET /health`

The endpoint reports whether the HTTP server is operational.

It must not call a model, connect to Weaviate or execute a query.

### 3. Query Endpoint

Implement:

`POST /api/query`

The request contains:

- `question`
- `access_level`

The access levels are those supported by the existing query application: `employee` and `manager`.

Preserve the existing semantics of question and access-level validation for the supported request fields.

Invalid access levels must be rejected rather than silently replaced with another access level.

The access level remains a query parameter, not an authenticated identity.

Each accepted request initiates exactly one sample query run.

### 4. Server-Sent Events

The query endpoint returns one SSE response per accepted request.

The stream communicates:

- The start of the query run, including the received question and access level.
- The demonstration note.
- Each completed pipeline step, including its name and duration.
- The successful completion of the run.
- The complete cited answer.

Each completed step must be delivered individually as the sample run progresses.

The server's schemas are the authoritative definition of the HTTP request and SSE event formats.

The design must define and document the event names, payloads, ordering and terminal behavior.

The existing frontend QueryRunReport contract is an internal application contract, not automatically the HTTP wire format.

The answer is returned whole, not as a stream of generated tokens.

### 5. Server-side Sample Run

Move the demonstration execution and its authoritative sample data from the browser to the server.

Reproduce the sample run established in UI Stage 4:

- `query-embedding`: 400 ms
- `subject-planning`: 300 ms
- `retrieval`: 500 ms
- `reranking`: 900 ms
- `answering`: 1400 ms
- `citation`: 300 ms

Each step is reported after its sample duration.

Preserve the sample answer body, Markdown formatting, inline citations and source list established in the previous stages.

Preserve the demonstration note and the request-specific information in the answer.

Update the demonstration answer's introductory line to reflect that the server, rather than the browser, produced it. It must remain clear that no real RAG pipeline ran.

The sample run data must have one authoritative owner on the server.

The frontend must contain no independent sample execution, sample answer or duplicate sequence of simulated pipeline steps.

### 6. Frontend Integration

Replace the browser-side stand-in with the HTTP/SSE integration.

Use `fetch` and `eventsource-parser` to consume the server's streaming response.

Adapt the server's reports and answer to the existing frontend query execution contract.

Preserve:

- assistant-ui LocalRuntime as the owner of chat messages.
- The existing ChatModelAdapter integration.
- The Stage Log's separate state ownership.
- Run numbering.
- The 500-line limit and whole-run eviction behavior.
- The existing successful-run presentation of the chat and Stage Log.
- The access level captured at submission.
- The restriction of one active query per frontend session.

Remove the browser-side stand-in after the HTTP/SSE integration is operational.

Do not introduce a second message store or an independent execution mechanism in the frontend.

### 7. Failed Requests and Interrupted Runs

Resolve Open Question OQ-2 of `docs/UI_BRIEF.md` for the HTTP/SSE integration.

The application must handle:

- A request rejected by the server before streaming starts.
- A server-side failure after streaming starts.
- An unavailable server.
- An interrupted stream or a stream that ends without a final answer.

The frontend passes on the messages of the stream as they come, with no analysis of their content or order.

The design must define the HTTP error responses and SSE failure semantics.

A failed query must stop the running indicator and allow the next question to be submitted.

If a Stage Log run has started, it must not remain indefinitely open or be presented as successfully completed after a failure.

Preserve earlier chat messages and Stage Log runs.

Use the existing assistant-ui error presentation where applicable. Any additional presentation changes required for failure handling must be identified in the design and approved by the engineer.

The frontend must not silently substitute a sample answer, automatically repeat the request or mix reports from different queries.

No raw exception traceback, secret or sensitive server configuration may be exposed to the frontend.

### 8. Development Configuration

Configure the existing Vite development server to proxy `/api` requests to FastAPI at `127.0.0.1:9300`.

Both development servers must listen on loopback addresses only.

The browser communicates with the backend through the Vite origin.

Do not introduce CORS configuration for this development architecture.

Preserve the existing frontend commands:

- `make ui-setup`
- `make dev`
- `make build`

Introduce:

- `make dev-backend`
- `make test-backend`

Document how to install the optional backend dependencies and start both development servers.

Preserve the existing explicit dependency installation approach.

### 9. Server Integration Boundary

Separate the HTTP/SSE transport from the execution of a query.

UI Stage 6 must be able to replace sample query execution with real RAG execution while preserving the HTTP/SSE contract and the frontend's successful-run presentation.

The server's sample execution must not be embedded in the transport or response serialization logic in a way that prevents this replacement.

The current stage defines the required result, not the implementation files or steps of UI Stage 6.

### 10. Verification and Documentation

Add backend tests using pytest and FastAPI TestClient.

Verify:

- The health endpoint.
- Valid query requests for both access levels.
- Invalid request rejection.
- The complete sample SSE event sequence.
- Event payloads and ordering.
- Sample answer text and sources.
- Error and terminal-event semantics.
- Independent sequential requests.

Verify progressive SSE delivery through a running HTTP server. Reading the complete response after the stream has finished is not sufficient to establish incremental delivery.

Verify the frontend in the browser, including the successful query lifecycle and failure recovery.

Update `docs/PROJECT_MAP.md` to reflect the actual frontend and backend structure.

Document the HTTP/SSE contract, sample run ownership, development commands and integration boundaries.

Preserve the existing Python regression tests.

## Out of Scope

- Real RAG execution.
- OpenAI client initialization or model calls.
- Weaviate connections and collection checks.
- Integration with yapypl traces or spans.
- Pipeline input/output details.
- Expandable Stage Log details.
- LLM token streaming.
- WebSockets.
- Persistent conversation or Stage Log storage.
- Multi-user authentication and authorization.
- Concurrent query execution within one frontend session.
- Production deployment.
- Automatic retries and SSE reconnection.
- User-facing request cancellation.

## Acceptance Criteria — Done When

1. The FastAPI server starts using `make dev-backend` at `http://127.0.0.1:9300`.
2. `GET /health` responds successfully.
3. OpenAPI documentation and Swagger UI are available.
4. The frontend starts using `make dev` at `http://127.0.0.1:5173`.
5. Submitting a question sends one HTTP request to `POST /api/query` through the Vite proxy.
6. The server receives the submitted question and access level.
7. The server reproduces the sample query run established in UI Stage 4.
8. The Stage Log receives and displays each completed step progressively from the SSE stream.
9. The complete cited answer appears after the run's successful completion.
10. The successful-run chat and Stage Log behavior remains unchanged.
11. Multiple sequential queries preserve chat history and numbered Stage Log runs.
12. The Stage Log retains its 500-line limit and whole-run eviction behavior.
13. Rejected requests and interrupted or failed runs terminate the running state and allow subsequent questions.
14. Failed runs are not presented as successful runs.
15. The browser-side stand-in and duplicate sample data are removed.
16. The HTTP/SSE contract permits replacing the sample execution with the real RAG pipeline in UI Stage 6.
17. `make test-backend` passes.
18. TypeScript verification and `make build` succeed.
19. The existing Python regression tests pass.
20. The complete application works without Weaviate, OpenAI API calls or Kiro Crew.
21. The server, HTTP/SSE contract and development workflow are documented.

## Expected Deliverables

Produce a specification containing:

- Research findings.
- Requirements.
- Technical design.
- Implementation tasks.
- Verification plan.

The implementation must result in a working frontend and FastAPI backend communicating through HTTP/SSE, reproducing the accepted sample query run and ready for UI Stage 6 — Real Answers.

Do not begin implementation until the specification and implementation plan have been reviewed and approved by the engineer.
