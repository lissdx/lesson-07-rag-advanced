# UI Stage 4 — Stage Log on a Stand-in

## Context

Project: `lesson-07-rag-advanced`.

UI Stage 3 — Chat on a Stand-in is completed and accepted.

The standalone frontend provides a working assistant-ui chat with an access-level selector, a running indicator, conversation history, Markdown answer rendering and a separate list of cited sources.

The assistant-ui LocalRuntime owns the chat messages. A ChatModelAdapter connects the runtime to a browser-side stand-in.

The next step is to introduce the Stage Log and extend the existing stand-in to demonstrate the execution of a query pipeline before returning its answer.

## Objective

Implement a working Stage Log below the chat composer.

The browser-side stand-in must demonstrate a sequence of pipeline steps, reporting each completed step individually before returning the sample cited answer.

The complete interaction must work in the browser without a backend or a real RAG execution.

## Research

Investigate:

- The existing query pipeline, its processor names and their execution order.
- The existing frontend runtime and stand-in integration.
- Suitable established components for presenting a scrollable Stage Log.
- The supported integration mechanisms for reporting query progress while preserving the existing assistant-ui running state and answer presentation.
- The ownership and lifecycle of Stage Log state independently of chat message state.

Determine how the stand-in can report incremental progress and return the final answer through the existing integration boundary.

Present unresolved architectural decisions to the engineer.

## Expected User Experience

The application presents the existing chat and composer, with a Stage Log below them.

The user:

1. Enters a question and selects an access level.
2. Submits the question.
3. Sees the question and the assistant-ui running indicator.
4. Sees individual completed pipeline steps appear in the Stage Log, one by one.
5. Sees the name and duration of each completed step.
6. Receives the complete sample cited answer after the last step has been reported.
7. Can scroll through the Stage Log, back to earlier runs, and compare them.
8. Can submit another question.

The chat retains previous questions and answers.

The Stage Log keeps every run of the page, one after another, so that runs can be compared.

## Requirements

### 1. Stage Log Presentation

Introduce a Stage Log below the chat composer.

Each completed step is represented by one row containing:

- Step name.
- Execution duration.
- Completion indicator.

Rows appear in execution order.

The runs are numbered in order. Each run opens with a start line naming the access level and the question, and closes with an end line.

The Stage Log must be independently scrollable when its content exceeds the available space. The chat and its composer must remain usable.

The Stage Log follows the existing IntelliJ Light theme and the established component reuse approach.

### 2. Sample Pipeline Execution

Extend the existing browser-side stand-in to demonstrate a complete sample query run.

The sample sequence must correspond to the existing query pipeline's processor names and execution order.

Use deterministic demonstration data for the step names, durations and final answer.

The sample run includes visible delays between completed steps, allowing the user to observe the Stage Log being populated progressively.

The sample durations are demonstration values, not measurements of actual pipeline execution.

The Stage Log must be identifiable as demonstration data.

### 3. Query Lifecycle

When a question is submitted:

- Append the start line of the new run below the earlier runs.
- Preserve the existing assistant-ui running indicator.
- Append each completed step to the Stage Log as the stand-in reports it.
- Return the complete sample cited answer after all sample steps have been reported.

When the run completes, append its end line. The Stage Log keeps every run of the page, in order, until the page is reloaded. It keeps at most 500 lines; past that, the oldest runs are dropped whole.

Changing the access level during a run must not affect that run.

Preserve the existing restriction of one running request at a time.

### 4. Integration Boundary

The Stage Log must display progress reported by the query execution mechanism. The start line, the steps and the end line are reported by the run; the Stage Log presentation measures nothing.

The Stage Log presentation must not generate its own simulated pipeline execution or maintain a separate sequence of execution timers.

The existing assistant-ui runtime continues to own the chat messages.

Each submitted question must initiate one sample query run that produces both the incremental stage updates and the final answer.

The sample run data must have one authoritative owner.

The browser-side stand-in must be replaceable by the HTTP/SSE integration in UI Stage 5 without modifying the chat or Stage Log presentation components.

UI Stage 5 must be able to reproduce the sample run established by this stage.

### 5. Existing Chat Behavior

Preserve the accepted behavior of UI Stage 3:

- Question submission and access-level selection.
- Independent sequential queries.
- Conversation history within the current page.
- Running indicator.
- Complete Markdown answer with inline citations and a separate Sources list.
- Prevention of concurrent submissions.

Do not introduce token-by-token answer generation.

### 6. Development and Documentation

Preserve the existing development commands:

- `make ui-setup`
- `make dev`
- `make build`

`make dev` and `make build` print no warning about `vite.config.ts`.

Document the Stage Log, its state ownership, the sample run data and the integration with the existing query execution mechanism.

Update `docs/PROJECT_MAP.md` to reflect the actual frontend structure.

Preserve the existing Python application, CLI commands and evaluation framework.

## Out of Scope

- FastAPI implementation.
- HTTP and SSE integration.
- Server event schemas and wire format.
- Real RAG execution.
- Integration with yapypl traces or spans.
- Measurement of actual pipeline execution durations.
- Step input and output details.
- Expandable step details.
- Failed or refused query handling.
- Persistent Stage Log history.
- Concurrent query execution.
- LLM token streaming.
- Authentication and authorization.

## Acceptance Criteria — Done When

1. The application starts using `make dev` at `http://127.0.0.1:5173`.
2. The Stage Log is displayed below the chat composer in the existing IntelliJ Light theme.
3. Submitting a question initiates one sample query run.
4. The assistant-ui running indicator remains visible while the sample run is in progress.
5. Completed step rows appear individually and progressively, rather than all at once.
6. Each row displays the step name, sample duration and completion indicator.
7. The sample steps follow the existing query pipeline's execution order.
8. The complete cited answer appears only after all sample steps have been reported.
9. The Stage Log can be scrolled independently of the chat.
10. The completed Stage Log remains visible after the answer arrives.
11. Submitting another question appends a new numbered run below the earlier ones; each run shows its start line, its steps and its end line, and the earlier runs stay.
12. Previous chat messages remain visible, and concurrent submissions remain prevented.
13. Reloading the page clears the conversation and Stage Log.
14. The integration boundary permits replacing the stand-in with HTTP/SSE without modifying the chat or Stage Log presentation components.
15. The application works without FastAPI, Weaviate, Kiro Crew or external model calls.
16. TypeScript verification and `make build` succeed.
17. The existing Python regression tests pass.
18. The Stage Log, sample run and their integration are documented.

## Expected Deliverables

Produce a specification containing:

- Research findings.
- Requirements.
- Technical design.
- Implementation tasks.
- Verification plan.

The implementation must result in a working standalone Chat UI with a progressively populated Stage Log, ready for UI Stage 5 — Server with Sample Data.

Do not begin implementation until the specification and implementation plan have been reviewed and approved by the engineer.
