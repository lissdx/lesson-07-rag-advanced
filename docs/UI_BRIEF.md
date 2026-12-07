# UI brief

The web page of the NovaOps RAG: why it is built, how it looks and works, what is decided and what is open. It is the background of the UI stages; a stage's requirements come from its stage file only. The RAG itself is described in [`HOMEWORK_BRIEF.md`](HOMEWORK_BRIEF.md).

## 1. Vision

A web page on which a person asks the NovaOps assistant a question and sees how the pipeline answers it: the chat with the cited answer, and below it the log of the steps that produced it.

## 2. Motivation

The project is shown to people who will not run it: Weaviate, an OpenAI key and an ingest stand between a reader and the first answer. The page, and its screenshot in the README, let them see the work, above all the steps of the pipeline. The command `query` stays as it is; the page is one more way to ask the same pipeline.

## 3. Objectives

- A chat on assistant-ui, in Kiro Crew's IntelliJ light look.
- A stage log that shows each step of a run as it ends: what it took and what it gave.
- A FastAPI server that runs the real query pipeline once per question and streams the run to the page.
- A screenshot of the page in the README.

## 4. Target Architecture

### 4.1 The screen and the happy path

```text
┌──────────────────────────────────────────────┐
│ chat: the questions and their cited answers   │
│   while a question runs: a running indicator  │
├──────────────────────────────────────────────┤
│ composer: the question, the access level, ⏎  │
├──────────────────────────────────────────────┤
│ stage log, for the developer, scrollable:     │
│   ✓ rewriting  0.4 s  took … → gave …         │
│   ✓ planning   0.3 s  took … → gave …         │
│   ⟳ retrieval  …                              │
└──────────────────────────────────────────────┘
```

The user types a question, picks the access level and presses Enter. The chat shows the question and a running indicator, so the user never faces an empty screen. Meanwhile the stage log adds one row as each step ends: its name, its time, what it took and what it gave, as the eval's results file records them; a row opens, and the log scrolls back. When the run ends, the answer takes the indicator's place with its sources, whole, as answering returns it.

### 4.2 How it works

```text
browser ── Vite :5173 ──/api──> FastAPI :9300 ──> one run of the query pipeline per question
   ^                                                  │
   └──────────── SSE: stage, stage, …, answer ────────┘
```

- **The server is one more entry point of the query pipeline,** beside the command `query`. For each question it builds the pipeline with `create_query_pipeline` and `QuestionFeederHandler` holding the request's one question, and runs it once, as `query` does. What is costly to open, the OpenAI client, the Weaviate connections and the strategies, is opened once when the server starts. The server checks no collection: `make dev-backend` runs `doctor chunks` and `doctor subjects` first and starts the server only when both are ready.
- **The stream.** The server answers a question with Server-Sent Events (SSE) on one HTTP response: a `stage` event when a step ends, for the log, and one `answer` event at the end, with the answer and its sources, for the chat. The browser reads it with `fetch` and `eventsource-parser`, as assistant-ui's Vite example does. The event format is ours: the server's schemas define it and its tests pin it.
- **The steps from the trace.** yapypl records each handler call as a span of the run's trace. The server observes the processor call spans on the global tracer provider and sends each as a `stage` event, with the handler's name and the span's time; nothing of the pipeline is written in the server. The trace is observed for the whole server, so two runs at the same time may mix their steps (OQ-3).
- **Development,** as in the lab: the Vite dev server forwards every `/api` request to FastAPI, so the browser sees one origin and the server needs no CORS. Both listen on `127.0.0.1` only.

### 4.3 Where it lives

```text
src/
├── CLAUDE.md             the rules of the Python code; a line says they cover Python only
├── rag_advanced/
│   ├── query/            the query pipeline and the command query
│   └── server/           the HTTP interface, laid out as backend/server/ of the lab
│       ├── main.py       the FastAPI app, GET /health
│       └── query/        router.py (POST /api/query, the SSE stream), schemas.py (the request, the events),
│                         query_execution.py (the boundary), pipeline_query_execution.py (the run of the pipeline),
│                         query_resources.py (opened once), run_step_span_processor.py (the steps from the trace)
└── ui/                   the frontend, a project of its own (package.json), with its own CLAUDE.md
```

FastAPI is an optional extra of the package, `server`, so the commands and the eval do not install it.

### 4.4 The stack

| Technology | What it does in our page |
| --- | --- |
| React 19 | Components and rendering: the page, the chat, the stage log |
| TypeScript | Types: the event format and the stand-in's sample run are checked when the page is built |
| Vite | The development server (instant reload, the `/api` proxy to FastAPI) and the production build |
| npm | Installs the page's packages and pins them in `package-lock.json`, as in the lab |
| Tailwind CSS 4 | Styling through utility classes, used by assistant-ui's components and by ours |
| IntelliJ Light theme (one CSS file of ours) | The colours of Kiro Crew's `intellij-light` palette; shadcn's variables are defined from them |
| `tw-animate-css` | The animations of assistant-ui's components: the running indicator, a message or a log row appearing |
| Lucide React | Icons: send, spinner, check, error |
| assistant-ui (`@assistant-ui/react`, MIT) | The chat: the message list, the composer, the running state; its runtime owns the messages |
| `@assistant-ui/react-markdown`, `remark-gfm` | Render the answer as Markdown: lists, bold, tables |
| shadcn/ui (`components.json`, `class-variance-authority`, the `cn` helper) | The component infrastructure that assistant-ui's installer builds on: it copies the components into our code and combines their Tailwind classes |
| `eventsource-parser` | Reads the server's SSE stream (from stage 5) |
| FastAPI | The server's HTTP interface: `GET /health`, `POST /api/query`; OpenAPI and Swagger UI |
| Uvicorn (in `fastapi[standard-no-fastapi-cloud-cli]`) | The ASGI server under FastAPI; `fastapi dev` runs it with reload |
| Pydantic v2 | The request and the events at the HTTP boundary: validation and JSON |
| pytest + `TestClient` | The contract tests: they read the stream and compare every event |

### 4.5 The look

The colours of Kiro Crew's IntelliJ Light theme: a light grey background (`--bg: #eff0f2`) and a blue accent (`--accent: #5a8fd4`). The source is the `intellij-light` palette of Kiro Crew at revision `d8aee993243489b4cbfb5fa4b91151dfbf39d7d3`, `website/src/styles/theme-palettes.css`, lines 627 to 651, under Apache-2.0. Only its colour values are taken, into one CSS file of ours, with the source and the licence named beside them. assistant-ui's components take their colours from shadcn's CSS variables (`--background`, `--foreground`, `--muted`, `--border`, …), and that file defines them from the palette's values. The same name can mean different things: the palette's `--muted` is a text colour and becomes shadcn's `--muted-foreground`; shadcn's `--muted` is a background. Where the palette has a matching colour, a supplied component takes it from the theme; where it has none, the component keeps its own colour. The page uses the system font.

## 5. Implementation Roadmap: the UI stages

The stages live in [`docs/ui-stages/`](ui-stages/), one file per stage, `ui-stage-<N>-<name>.md`. A spec is written from exactly one stage file and lives in `.kiro/specs/ui-stage-<N>-<name>/`; the stage's "Done when" is its acceptance. A stage starts when the previous one works.

1. **Repository preparation.** The places and the rules, no code: `src/ui/` with its `CLAUDE.md`; the line in `src/CLAUDE.md`; the page's entries in `.gitignore` and `docs/PROJECT_MAP.md`; a pointer from `HOMEWORK_BRIEF.md` to this brief.
2. **Dependencies and an empty page.** The Vite project in `src/ui/` with the stack of 4.4, the IntelliJ Light theme file, assistant-ui installed; `make ui-setup`, `make dev`, `make build`. Done when `make dev` opens an empty page titled "NovaOps RAG" in the look of 4.5 and `make build` passes.
3. **Chat on a stand-in.** The chat and the composer with the access level; a stand-in in the browser answers with a sample: the running indicator, then a sample cited answer.
4. **Stage log on a stand-in.** The log below the composer; the stand-in plays sample stage rows one by one before its answer.
5. **Server with sample data.** The FastAPI server: `GET /health`, and `POST /api/query`, which streams the sample run of stage 4 from its fixtures as SSE; the stand-in is removed; `make dev-backend`, `make test-backend`. No model call.
6. **Real answers.** The server runs the query pipeline once per question; the stream carries a `stage` event as each step ends, with its name and time, from yapypl's spans, and the real `answer`. Checked with model calls on the engineer's word.
7. **What each step took and gave.** The pipeline adds to each step's event what the step took and what it gave; a log row opens to show them. Deferred: it needs changes across the query pipeline, which the engineer does not take now (OQ-1).
8. **Screenshot.** Done with UI stage 6: the README shows the screenshot of its page and says how to start it.

## 6. Engineering Principles

- Reuse before rewrite: assistant-ui's components and examples; the lab as the reference for the repository's organization.
- Small stages; each works before the next starts.
- No library and no layer before a stage needs it.
- The page changes the pipeline only where stage 7 says; the command `query` and the eval answer as before.
- The event format has one owner, the server's schemas, and its tests pin it.
- Pin the versions of the page's packages, assistant-ui's above all; name the Kiro Crew revision the palette comes from.
- No model call without the engineer's word.

## 7. MVP Success Criteria

A question asked on the page shows the running indicator, the stage rows as the steps end, then the real cited answer; an employee's question shows no manager source; the README carries the page's screenshot.

## 8. Project References

- The RAG: [`HOMEWORK_BRIEF.md`](HOMEWORK_BRIEF.md), [`PROJECT_MAP.md`](PROJECT_MAP.md); `create_query_pipeline` and the request in `src/rag_advanced/query/main.py`; what the eval records per step in `evals/results_file.py`.
- The lab, `crew-sdk-chat-lab` (https://github.com/lissdx/crew-sdk-chat-lab; local copy `/Users/lissdx/dev/ai-engineering/CrewApps/crew-sdk-chat-lab`): a reference for the repository's organization and the stage-by-stage work, read, not copied: `docs/BRIEF.md`, `docs/stages/`, `docs/backend.md`, `Makefile`, `ui/vite.standalone.config.ts`. Spec Builder does not read it: what the project takes from it, the repository's layout, is already in sections 4.2 and 4.3.
- Kiro Crew: https://github.com/kirodotdev/KiroCrew, at revision `d8aee993243489b4cbfb5fa4b91151dfbf39d7d3`; the source of the IntelliJ Light palette, `website/src/styles/theme-palettes.css`, lines 627 to 651.
- assistant-ui: https://www.assistant-ui.com/docs; `examples/with-react-router` in https://github.com/assistant-ui/assistant-ui (Vite; a backend's SSE stream read through `useExternalStoreRuntime` and `eventsource-parser`). The page takes from it the reading of the stream; its messages live in `LocalRuntime` (UI stage 3).

## 9. Current Status

2026-12-07: the RAG is done for the homework (`HOMEWORK_BRIEF.md`, stages 1–11). UI stage 1 is done (commit `7f78e96`); UI stage 2 is done; UI stage 3 is done; UI stage 4 is done; UI stage 5 is done; UI stage 6 is done, and the README shows a screenshot of its page, which also completes UI stage 8. UI stage 7 is deferred (OQ-1). The UI work is done for now.

## 10. Open Questions

- **OQ-1. Where a step's "took → gave" comes from (stage 7).** The handler records it, a span attribute carries it, or a wrapper around each handler call takes it; yapypl v0.1.0 has no middleware. Left open: UI stage 7 is deferred, since each way needs changes across the query pipeline.
- **OQ-2. A refused request or a failed run (stage 5).** Resolved in UI stage 5: a refused request gets a 422 before any event; a run that fails after its start ends with an `error` event; the page stops the indicator, shows the error in the chat and closes the run in the log with "Run N failed".
- **OQ-3. Two questions at the same time** share the Weaviate and OpenAI clients; whether the Weaviate client allows it is not checked. From UI stage 6 the steps of two overlapping runs may also mix in their streams, since the trace is observed for the whole server; keeping them apart is an architectural question left open. A known limit while the page serves one chat.
