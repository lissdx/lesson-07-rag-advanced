# UI Stage 3 — Chat on a Stand-in

## Context

Project: `lesson-07-rag-advanced`.

UI Stage 2 — Frontend Foundation is completed and accepted.

The standalone frontend in `src/ui/` is operational. React, TypeScript, Vite, Tailwind CSS, shadcn/ui with Radix, and assistant-ui are installed and configured.

The application displays an empty page titled "NovaOps RAG" using the IntelliJ Light color palette.

The next step is to introduce the actual Chat UI using assistant-ui components, without connecting the existing RAG pipeline or introducing a backend server.

## Objective

Implement a working standalone Chat UI using the original assistant-ui components and a browser-side stand-in.

By the end of Stage 3, the user must be able to enter a question, select an access level, submit the question, observe the running state and receive a sample cited answer.

The complete interaction must work in the browser without a backend.

## Research

Investigate:

- The official assistant-ui Chat Components and their installation through the configured Component Registry.
- The assistant-ui runtime options for integration with a custom backend.
- The official `examples/with-react-router` implementation.
- The integration of the message composer, running state, message history and answer rendering.
- The supported mechanism for supplying application-specific request parameters, including the access level.
- The integration of Markdown rendering with assistant-ui.

Determine the appropriate runtime and integration mechanism for the current stand-in and its subsequent replacement with HTTP/SSE.

Present unresolved architectural decisions to the engineer.

## Expected User Experience

The application presents a chat with a message composer at the bottom.

The user:

1. Enters a question.
2. Selects an access level: `employee` or `manager`.
3. Submits the question.
4. Sees the question appear in the conversation.
5. Sees a running indicator while the stand-in processes the request.
6. Receives a complete sample answer containing Markdown and source citations.
7. Can submit another question after the current request completes.

Previous questions and answers remain visible within the current conversation.

The visual appearance follows the IntelliJ Light theme established in UI Stage 2.

## Requirements

### 1. Chat Components

Install and integrate the original assistant-ui components required for the described user experience.

The chat must provide:

- A message list.
- User and assistant messages.
- A message composer.
- Message submission.
- A running indicator.
- Markdown answer rendering.
- Scrolling through the conversation.

The assistant-ui runtime owns the chat messages.

Preserve the existing Radix-based component configuration and IntelliJ Light theme.

### 2. Access Level Selection

Provide an access level selector within the composer area.

The available values are:

- `employee`
- `manager`

The selected access level accompanies the submitted question to the stand-in.

The access level selector represents a RAG request parameter, not user authentication.

### 3. Browser-side Stand-in

Implement a browser-side stand-in that receives the submitted question and access level.

The stand-in produces a deterministic sample cited answer without communicating with a backend or calling a model.

The sample interaction includes a visible running state followed by the complete answer.

The sample answer is clearly identifiable as demonstration data rather than the result of a real RAG execution.

The browser-side stand-in must be replaceable by the HTTP/SSE integration in UI Stage 5 without modifying the chat presentation components.

### 4. Answer Presentation

Display the complete answer using assistant-ui's message rendering.

The sample answer must demonstrate:

- Ordinary text.
- Markdown formatting.
- A list.
- Source citations.

The sample answer follows the existing query pipeline's citation format: source names appear in square brackets within the answer text, and the cited sources are displayed separately below the answer.

The answer is displayed as a complete message, not as simulated token-by-token generation.

### 5. Conversation Behavior

Support multiple sequential questions within the current browser session.

Each submitted question produces one assistant answer.

Previous questions and answers remain available in the conversation.

Each question is treated as an independent request. Conversational RAG, conversation persistence and previous-message context are not introduced.

While a request is running, prevent submission of another request.

### 6. Development and Documentation

Preserve the existing development commands:

- `make ui-setup`
- `make dev`
- `make build`

Document the installed assistant-ui components, selected runtime and stand-in integration.

Update `docs/PROJECT_MAP.md` to reflect the actual frontend structure.

Preserve the existing Python application, CLI commands and evaluation framework.

## Out of Scope

- Stage Log and pipeline execution trace.
- FastAPI implementation.
- HTTP and SSE integration.
- WebSockets.
- Real RAG execution.
- LLM token streaming.
- Conversational RAG and memory.
- Persistent conversation history.
- Multiple chat sessions.
- Message editing and regeneration functionality.
- Request cancellation.
- Authentication and authorization.
- RAG parameter configuration beyond access level.
- Document upload and attachment processing.

## Acceptance Criteria — Done When

1. The application starts using `make dev` at `http://127.0.0.1:5173`.
2. The original assistant-ui Chat UI is rendered in the IntelliJ Light theme.
3. The user can enter and submit a question through the message composer.
4. The user can select either `employee` or `manager`.
5. The stand-in receives the submitted question and the selected access level.
6. The submitted question appears in the conversation.
7. A running indicator is visible before the answer arrives.
8. The complete sample answer appears with Markdown formatting and source citations.
9. Multiple sequential questions and answers remain visible in the conversation.
10. Another request cannot be submitted while the current request is running.
11. The stand-in integration boundary permits its subsequent replacement with HTTP/SSE without modifying the chat presentation components.
12. The application works without FastAPI, Weaviate, Kiro Crew or external model calls.
13. TypeScript verification and `make build` succeed.
14. The existing Python regression tests pass.
15. The selected runtime, frontend structure and stand-in integration are documented.

## Expected Deliverables

Produce a specification containing:

- Research findings.
- Requirements.
- Technical design.
- Implementation tasks.
- Verification plan.

The implementation must result in a working standalone Chat UI, ready for UI Stage 4 — Stage Log on a Stand-in.

Do not begin implementation until the specification and implementation plan have been reviewed and approved by the engineer.
