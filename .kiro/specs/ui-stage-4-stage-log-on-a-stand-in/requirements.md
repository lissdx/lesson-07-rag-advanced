# Requirements: UI stage 4, Stage log on a stand-in

## Introduction

[`docs/ui-stages/ui-stage-4-stage-log-on-a-stand-in.md`](../../../docs/ui-stages/ui-stage-4-stage-log-on-a-stand-in.md), "Objective": "Implement a working Stage Log below the chat composer. The browser-side stand-in must demonstrate a sequence of pipeline steps, reporting each completed step individually before returning the sample cited answer. The complete interaction must work in the browser without a backend or a real RAG execution."

The stage document is the one source of these requirements ([`.kiro/steering/specs-from-stages.md`](../../steering/specs-from-stages.md), rule 2). [`docs/UI_BRIEF.md`](../../../docs/UI_BRIEF.md) is background: section 4.1 (the screen, with the stage log below the composer), section 4.4 (the stack) and section 5, item 4: "The log below the composer; the stand-in plays sample stage rows one by one before its answer."

The previous stage is accepted (rule 5): UI stage 3 is commit `1a45b34`; commit `6e8b5f6` records its acceptance, with the engineer's browser report in task 10.3 of [`.kiro/specs/ui-stage-3-chat-on-a-stand-in/tasks.md`](../ui-stage-3-chat-on-a-stand-in/tasks.md); `docs/UI_BRIEF.md`, section 9, says "UI stage 3 is done; UI stage 4 is next."

The stage asks for research findings, requirements, a design, tasks and a verification plan. The research findings, with every version, and the verification plan are in `design.md`; these requirements name no version.

After the first approval of these requirements (commit `4ee0f9a`), the engineer changed the stage document (commit `51ea8b7`): the stage log keeps every run of the page instead of emptying itself for the next one, at most 500 lines, the oldest runs dropped whole past that; the runs are numbered; each run opens with a start line, naming the access level and the question, and closes with an end line, both reported by the run. These requirements follow the changed document.

### What the repository holds today

Read on 2026-12-07, at commit `5b9e67a`:

- **`src/ui/`** tracks, besides its configuration files: `src/main.tsx`, `App.tsx`, `index.css`, `intellij-light-theme.css`, `lib/utils.ts`, `hooks/use-copy-to-clipboard.ts`; `query/query-contract.ts` and `query/query-stand-in.ts`; `runtime/query-runtime-provider.tsx` and `runtime/access-level-run-config.ts`; `components/access-level-select.tsx`; `components/assistant-ui/elements/` with `thread.aui.tsx`, `markdown-text.tsx`, `sources.aui.tsx` and `tooltip-icon-button.tsx`; and `components/ui/` with `badge`, `button`, `label`, `select` and `tooltip`.
- **`App.tsx`** draws a `main` of the window's height: the heading "NovaOps RAG", then the Thread in a box that takes the rest. The composer is the bottom of the Thread; nothing is drawn below it.
- **The runtime.** `query-runtime-provider.tsx` creates assistant-ui's `LocalRuntime` with `useLocalRuntime` and a `ChatModelAdapter` whose `run` passes the newest question and the access level to the stand-in, waits for its answer and returns it as one result: the text part, then one document source part per source. The runtime owns the messages.
- **The stand-in.** `query-stand-in.ts` exports `answerQuery(request): Promise<QueryAnswer>`. It waits `STAND_IN_WAIT_MS`, 1500 milliseconds, then returns the sample answer: a first line that says it is a demonstration and names the access level and the question, a fixed body, and the sources `handbook/severance.md` and `handbook/making-a-career.md`. Only the runtime module imports it.
- **The contract.** `query-contract.ts` holds the access levels (`employee`, `manager`), the default (`employee`), `QueryRequest` (the question and the access level) and `QueryAnswer` (the text and the sources).
- **The running indicator** is the Thread's `indicator` part: a pulsing `●`, labelled "Assistant is working", in the place of the answer while the run lasts.
- **The steps of the query pipeline.** `create_query_pipeline` in `src/rag_advanced/query/main.py` (lines 229 to 258) adds the processors in this order: `QueryRewritingProcessorHandler`, only when `rewriting` of `[query.defaults]` is on; `QueryEmbeddingProcessorHandler`; `SubjectPlanningProcessorHandler`; `RetrievalProcessorHandler`; `RerankingProcessorHandler`; `AnsweringProcessorHandler`; `CitationProcessorHandler`. Each handler gives its name to yapypl in its constructor: `query-rewriting`, `query-embedding`, `subject-planning`, `retrieval`, `reranking`, `answering`, `citation`. `settings.toml` sets `rewriting = false` (line 50). The feeder, `questions`, and the collector, `cited-answers`, are not processors.
- **yapypl's spans** name each handler call `<handler role> <handler name>` and record the handler's name in the attribute `yapypl.handler.name` (`yapypl/_tracing/_names.py` of the installed v0.1.0).
- **The eval's results file** names the steps of its models otherwise: `rewriting`, `embedding`, `planning`, `reranking`, `answering` (`evals/results_file.py`, lines 130 to 136). These are the steps that call a model, not the pipeline's processors.
- **The warning.** `make build` prints Vite's warning that `vite.config.ts` uses `__dirname` (`vite.config.ts:11:25`), "Use `import.meta.dirname` instead"; UI stage 2 (task 4.5's note) and UI stage 3 (task 4's note) recorded it and left it open. It prints a second warning, a JS chunk of 1,098.87 kB over Vite's 500 kB advice, which is about the bundle, not `vite.config.ts`.
- **`docs/PROJECT_MAP.md`** shows `src/ui/` as UI stage 3 left it, and `docs/ui-stages/` with the documents of UI stages 1 to 3. The stage 4 document, added in commit `5b9e67a`, is not in the tree.
- **Files outside this stage.** The working tree holds untracked files: a `STOP` file in eight homework spec folders (`stage-1`, `stage-4`, `stage-6` to `stage-11`) and in `.kiro/specs/ui-stage-2-frontend-foundation/` and `.kiro/specs/ui-stage-3-chat-on-a-stand-in/`, and `.kiro/specs/store-in-each-chunk-the/`.
- **Python tests.** UI stage 3 recorded `709 passed, 32 deselected` for `uv run pytest` on 2026-12-07; the build records its own count before it changes anything.
- **The stage document** changed in commit `51ea8b7`, after commit `5b9e67a`: user experience item 7 and the paragraph after it, a paragraph of its Requirement 1, the list and the paragraphs of its Requirement 3 on what a submission does, with the cap of 500 lines, the first paragraph of its Requirement 4, the out-of-scope item "Browsing the logs of previous query runs" (removed), and "Done when" item 11. "Done when" has no item for the cap.

### Decisions

The stage asks to present unresolved decisions to the engineer. Five change these requirements; the last two come from the change of the stage document. The engineer answered all five; the requirements below follow the answers.

1. **`sample-steps`: which steps the sample run shows.** The stage asks for "the existing query pipeline's processor names and execution order". `create_query_pipeline` adds `query-rewriting` only when `rewriting` is on, and `settings.toml` sets it off. Options:
   - **A (recommended):** the six processors of a run at the defaults of `settings.toml`, in the order `create_query_pipeline` adds them: `query-embedding`, `subject-planning`, `retrieval`, `reranking`, `answering`, `citation`. It is the run that `uv run query` makes without `parameters` (Requirement 3.1).
   - **B:** all seven processors, `query-rewriting` first: the run with rewriting on.

   **Answered A by the engineer.**
2. **`demo-marking`: how the stage log is identifiable as demonstration data.** Options:
   - **A (recommended):** the sample run says it. It carries one line, which the log shows above its rows: the steps and their durations are a sample, and no pipeline ran. The line names no place where the run was played, so that UI stage 5 can repeat it unchanged. The log's component holds no text about samples; a run that carries no such line shows none (Requirements 3.6, 5.3).
   - **B:** the log's component shows a fixed line above its rows with the same words, whatever the run reports. The line holds while the runs are samples, in UI stages 4 and 5.

   In both, the sample answer keeps its own first line, as in UI stage 3. **Answered A by the engineer.**
3. **`step-pacing`: how long the stand-in waits before it reports each step.** Options:
   - **A (recommended):** each step's wait is its sample duration, so that the log shows the time the visitor saw pass, and each step has one value. The design names the values: each at least 0.3 seconds; the whole run, from the submission to the answer, between 2 and 5 seconds (Requirement 3.4).
   - **B:** one fixed wait between rows, from 0.3 to 1 second, named by the design, apart from the shown durations, which can then take any values.

   **Answered A by the engineer.**
4. **`run-numbering`: who numbers the runs.** The stage says "The runs are numbered in order" and "The start line, the steps and the end line are reported by the run"; it names no owner of the number. Options:
   - **A (recommended):** the page numbers its runs, 1, 2, 3 and on, in the order they start. The number is held by the log's state and starts again at 1 after a reload, as the log does. The run reports no number, so the server of UI stage 5 needs none (Requirements 1.11, 5.9).
   - **B:** the run reports its number in its start: the stand-in counts its runs; from UI stage 5 the server counts them, and its count does not start again when the page is reloaded.

   **Answered A by the engineer, who adds:** "A run's number counts the starts since the page opened, not the runs kept." A run dropped by the cap of 500 lines keeps its number from being given again (Requirement 5.9).
5. **`end-line`: what the end line says.** The stage asks for an end line reported by the run and says nothing of its content. Options:
   - **A:** that the run ended, with its total time as the run reports it, such as "Run 2 ended · 3.8 s"; the sample's total is the sum of its step durations.
   - **B (recommended):** that the run ended, with its number only, such as "Run 2 ended". The run reports its end and nothing more; the stage asks for no figure beyond the durations of the steps (Requirement 1.12).

   **Answered B by the engineer.**

Two answers of UI stage 3 are carried over as the reading of this stage; the engineer may reopen either:

- **Documentation** (UI stage 3, decision `docs-place`, answer A): the new places are described in the rows of `docs/PROJECT_MAP.md`, and the modules that own the stage log's state and the sample run begin with a comment; no new document (Requirement 9).
- **The browser check** (UI stage 3, decision `browser-check`, answer A): the build first passes every check that needs no browser; then the engineer opens `http://127.0.0.1:5173` in their own browser and goes through a checklist (Requirement 11.2).

### How the stage is read

- **"Below the chat composer."** The composer is the bottom of the Thread. The stage log is a band of the page below the Thread, and the page keeps the window's height: the message list, the composer and the log share it, and the page as a whole does not scroll.
- **"Each completed step is represented by one row."** A row appears when its step ends; there is no row for a running step. `docs/UI_BRIEF.md`, section 4.1, sketches one (`⟳ retrieval …`); the stage does not ask for it. While the run lasts, the running state is the chat's indicator.
- **"Step name"** is the processor's name as its handler gives it to yapypl (`query-embedding`), shown as written, so that the names of UI stage 6, which come from yapypl's spans, read the same.
- **"Completion indicator"** is an icon that means done, from the icon set of the stack (Lucide, `docs/UI_BRIEF.md`, section 4.4), with a text alternative.
- **"Execution duration"** is the sample value the run reports, in seconds. The log measures nothing.
- **"Deterministic demonstration data"**: every run gives the same steps, in the same order, with the same durations, and the same answer for the same question and access level; no random value, clock or counter goes into the sample. The question and the access level change only the answer's first line, as in UI stage 3.
- **"The ownership and lifecycle of Stage Log state independently of chat message state."** The runs are held apart from the chat messages: the runtime's messages hold the questions and the answers, as in UI stage 3, and no step; the stage log's state holds the runs of the page. Its owner and the mechanism that fills it are the design's, from assistant-ui's documentation.
- **"The Stage Log keeps every run of the page."** The log keeps the runs from the opening of the page to its reload, in the order they started, within the cap of 500 lines; nothing is kept across a reload ("Persistent Stage Log history" stays out of scope). "Compare them" is done by scrolling back to an earlier run; the log adds no other way to compare (no runs side by side, no differences drawn).
- **"It keeps at most 500 lines; past that, the oldest runs are dropped whole."** A line is a start line, a run's line of decision `demo-marking`, a row or an end line, each counted once however the screen wraps it; the heading is not a line. WHEN a line is added and the log holds more than 500, the oldest runs go, whole and oldest first, until it holds 500 or fewer. The run that is being reported is never dropped; a sample run has 9 lines, so it never fills the log alone.
- **"Each run opens with a start line … and closes with an end line."** The start line is added when the run starts, before its first step; the end line when the run ends, after its last step. The run's line of decision `demo-marking` stands in each run, below its start line and above its rows.
- **The question in the start line** reads as the visitor typed it: no Markdown is applied, and its line breaks show as spaces.
- **"The query execution mechanism"** is, in this stage, the stand-in's run of one question: it reports its start, its line, its steps and its end, then returns the answer. From UI stage 5 it is the server's stream.
- **"The sample run data must have one authoritative owner."** One place holds the sample run: the names of the steps, in order, their durations, the line of decision `demo-marking`, the answer's fixed text, the rule of its first line and its sources. The access level and the question of the start come from the request, as those of the answer's first line do. The stand-in plays it; nothing else holds a copy.
- **"UI Stage 5 must be able to reproduce the sample run."** The sample run is a record that can be read apart from the code that plays it, so that UI stage 5 can give the same run: the same start, steps, durations, order, line and end, and the same answer with its sources. The form of the record is the design's; this spec names no file of UI stage 5 (steering rule 7).
- **"The chat and its composer must remain usable."** The log has a bounded height, named by the design; the message list keeps the rest, and the composer stays in view.
- **"Print no warning about `vite.config.ts`"** is the `__dirname` warning. The chunk-size warning is about the bundle; it stays and is reported.
- **The heading of the log** is "Stage log".

### Left to the design

These are design questions; where one needs the engineer, the design brings it as a decision:

- the mechanism that carries each reported step to the log while assistant-ui keeps its running state and the answer arrives as one message, from assistant-ui's documentation, with its source (the stage's "Research");
- the owner of the stage log's state, its lifecycle and how the log component reads it;
- the established component for the scrollable log, from the registries of `components.json` or shadcn/ui, and the icon of completion;
- the types of a step and of the run's reports in the contract;
- the form of the sample run's record (Requirement 3.8);
- the sample durations, under decision `step-pacing`, and the wording of the line of decision `demo-marking`;
- the height of the log and the format of a duration, such as `0.4 s` in the sketch of `docs/UI_BRIEF.md`, section 4.1;
- the wording of the start and end lines, within Requirements 1.11 and 1.12, and how one run is set apart from the next;
- the change to `vite.config.ts` that removes the warning;
- the version of every new package and of every command-line tool the build runs.

### Scope

In scope:

- the stage log in `src/ui/`: its presentation component, the owner of its state, the installed component it reuses, and its place on the page;
- the sample run and the stand-in that plays it, the contract types of a step and of the run's reports, and the runtime module that connects the run to the chat and to the log;
- the change to `vite.config.ts` that removes the warning;
- the packages these need, pinned;
- `docs/PROJECT_MAP.md` and the head comments of Requirement 9;
- the checks of the change set, `make build` and `uv run pytest`.

Out of scope:

- everything in the stage's "Out of Scope": FastAPI, HTTP and SSE, the server's event schemas and wire format, a real RAG run, yapypl's traces and spans, measured durations, what a step took and gave, rows that open, failed or refused runs, a log kept across a reload, concurrent runs, token streaming, authentication and authorization;
- a row for a running step;
- the chunk-size warning of `make build`;
- the `/api` proxy, `eventsource-parser`, an HTTP client;
- a dark theme or a theme switcher;
- every file under `src/rag_advanced/`, `tests/`, `evals/`, and the Python setup;
- `docs/UI_BRIEF.md`, `docs/HOMEWORK_BRIEF.md`, `README.md` and the stage documents: a mismatch is reported, not edited;
- any commit or push, any model call, any database operation, any install outside `src/ui/node_modules/`.

## Glossary

- **Stage document**: `docs/ui-stages/ui-stage-4-stage-log-on-a-stand-in.md`.
- **Frontend project**: the npm project in `src/ui/`.
- **Thread**: assistant-ui's chat component, our trimmed copy in `components/assistant-ui/elements/thread.aui.tsx`, with the message list and the composer.
- **Chat**: the message list and the composer with the access-level selector.
- **Stage log**, or **log**: the band below the chat that shows the runs of the page.
- **Step**: one processor of the query pipeline, as the run reports it when it ends: its name and its duration.
- **Row**: the line of one step in the log.
- **Line of the log**: a start line, a run's line of decision `demo-marking`, a row or an end line; what the cap of 500 counts.
- **Run**: what one submitted question starts: its start, its steps, reported one by one, and its end, then the answer.
- **Run number**: the count of the starts since the page opened, this run's included, from 1 (decision `run-numbering`).
- **Start line**: the line that opens a run in the log: its number, and the access level and the question that the run reports.
- **End line**: the line that closes a run in the log, when the run reports its end (decision `end-line`).
- **Sample run**: the record of the run the stand-in plays: the steps with their durations, the line of decision `demo-marking`, and the sample answer; its start takes the access level and the question from the request.
- **Sample answer**: the answer of UI stage 3: the first line, the fixed body in Markdown, and the sources.
- **Runtime**: assistant-ui's `LocalRuntime`, which holds the messages and runs a request.
- **Request**: one submitted question with the access level selected when it was submitted.
- **Stand-in**: the module of ours that plays the sample run for a request, in the browser, in place of the server of UI stage 5.
- **Runtime module**: `runtime/query-runtime-provider.tsx`, the one module that creates the runtime and connects it to the stand-in.
- **Presentation components**: the components that draw the page: the installed assistant-ui and shadcn/ui components, the access-level selector, the sources list, the log's component and `App.tsx`.
- **Theme file**: `src/ui/src/intellij-light-theme.css`.
- **Ordinary Python tests**: `uv run pytest`, which leaves out the `integration` and `weaviate` markers.
- **Change set**: every file the build adds, changes or deletes against the commit it starts from, which it records, apart from `src/ui/node_modules/` and `src/ui/dist/`.

## Requirement 1: The stage log

**User story:** As a visitor, I want to see the steps of the pipeline appear below the chat as they end, and keep the runs of my questions there, so that I see how each question is answered and can compare the runs.

#### Acceptance criteria

1. THE page SHALL show the stage log below the chat's composer, headed "Stage log". THE heading "NovaOps RAG", the chat and the document title SHALL stay as UI stage 3 left them.
2. THE log SHALL show the runs of the page in the order they started. EACH run SHALL show its start line, its line of 3.6, one row for each step it has reported, in the order of the reports, and, once it has ended, its end line; no row for a step that has not been reported.
3. EACH row SHALL show the step's name as reported, its duration as reported, in seconds in the format the design names, and a completion indicator with a text alternative.
4. THE log SHALL draw what the run reports and SHALL measure, compute or invent nothing: no line, row, name, duration, access level or question that the run did not report. The run's number is the page's (decision `run-numbering`, answer A).
5. THE log SHALL have a bounded height, named by the design. THE message list SHALL keep the rest of the window, and THE composer SHALL stay in view and work.
6. WHEN the lines and rows are taller than the log, THE log SHALL scroll on its own, apart from the message list, and the message list SHALL scroll apart from the log.
7. WHEN a line or a row is added, IT SHALL be scrolled into view in the log. THE visitor SHALL be able to scroll back through the runs, to the oldest run the log keeps, during a run and after it.
8. WHEN no question has been submitted since the page opened, THE log SHALL show its heading and no run.
9. THE log SHALL be a region labelled "Stage log"; its runs SHALL be a list, and the rows of each run a list.
10. THE log SHALL be built on an established component from the registries of `components.json` or shadcn/ui, installed through the shadcn/ui CLI, and on the icon set of the stack. No standard UI component SHALL be written by hand. THE design SHALL list each installed item with the files it adds; a file an installer adds that nothing imports SHALL be removed.
11. THE start line SHALL show the run's number and the access level and the question that the run reports. THE question SHALL read as the visitor typed it: no Markdown SHALL be applied and no HTML drawn; its line breaks show as spaces.
12. THE end line SHALL show the run's number and that the run ended, and nothing more (decision `end-line`, answer B).
13. EACH run SHALL be set apart from the next, so that the visitor sees where one run ends and the next begins; the design names how.

## Requirement 2: The look

**User story:** As the engineer, I want the log in the IntelliJ Light colours of the chat, so that the page keeps one look.

#### Acceptance criteria

1. THE log SHALL take its colours from the theme's variables. THE theme file SHALL NOT change; WHEN an installed component uses a CSS variable that the theme file does not define, THE design SHALL name it and SHALL bring its mapping to the engineer.
2. No file of ours outside the theme file SHALL hold a colour literal (hex, `rgb()`, `hsl()`, `oklch()` or a colour name). The modules written in this stage SHALL use no colour class of Tailwind's own palette (such as `text-green-600`). In a supplied component, a colour class of Tailwind's palette SHALL take the theme's colour where the theme has a matching one; where it has none, the supplied class SHALL stay, as UI stage 3 settled (decision `palette-classes`).
3. THE page SHALL keep one light theme: nothing sets a `.dark` class, and there is no theme switcher.
4. No font file and no font package SHALL be added.

## Requirement 3: The sample run

**User story:** As the engineer, I want the stand-in to play the steps of the real pipeline with sample values, so that the log shows now what UI stage 6 will fill with a real run.

#### Acceptance criteria

1. THE sample run SHALL report these steps, in this order, with these names: `query-embedding`, `subject-planning`, `retrieval`, `reranking`, `answering`, `citation`, the processors that `create_query_pipeline` adds at the defaults of `settings.toml` (decision `sample-steps`, answer A).
2. THE design SHALL quote the lines of `create_query_pipeline` and of each handler's constructor that give these names and this order.
3. EACH step SHALL have one sample duration, a demonstration value, not a measurement. THE sample SHALL be deterministic: every run reports the same steps, in the same order, with the same durations; no random value, clock or counter goes into it.
4. THE stand-in SHALL wait each step's sample duration before it reports that step, so that the rows appear one by one (decision `step-pacing`, answer A). EACH duration SHALL be at least 0.3 seconds, and the run, from the submission to the answer, SHALL take between 2 and 5 seconds. THE design SHALL name each value.
5. THE answer of the sample run SHALL be the sample answer of UI stage 3, unchanged: its first line, its fixed body and its sources, by Requirements 8 and 9 of [`.kiro/specs/ui-stage-3-chat-on-a-stand-in/requirements.md`](../ui-stage-3-chat-on-a-stand-in/requirements.md).
6. THE sample run SHALL carry one line that says the steps and their durations are a sample and that no pipeline ran, and SHALL name no place where the run was played; THE log SHALL show it in each run, below the run's start line and above its rows (decision `demo-marking`, answer A).
7. THE sample run SHALL have one owner: one place holds the step names, their order, their durations, the line of 3.6, the answer's fixed text, the rule of its first line and its sources. No other module SHALL hold a copy of any of them.
8. THE sample run SHALL be a record that can be read apart from the code that plays it, so that UI stage 5 can give the same run: the same start, steps, order, durations, line and end, and the same answer with its sources. THE design SHALL name its form.
9. THE stand-in SHALL call no backend, model or network. THE sources of the frontend SHALL call no `fetch`, `XMLHttpRequest`, `WebSocket`, `EventSource` or `navigator.sendBeacon`, and SHALL name no URL that the page requests.
10. THE stand-in SHALL always complete the run. A refused request or a failed run is UI stage 5's (`docs/UI_BRIEF.md`, OQ-2).
11. THE sample run SHALL report, in this order: its start, with the access level and the question of the request as it received them; its line of 3.6; its steps, by 3.4; and its end. THEN it SHALL return the answer.

## Requirement 4: The run of a question

**User story:** As a visitor, I want each question to add its own run to the log, then show its answer, so that every run of my questions stays in the log and I can tell them apart.

#### Acceptance criteria

1. WHEN a question is submitted, THE log SHALL add the new run's start line below the earlier runs, and THE earlier runs SHALL stay as they are.
2. WHILE the run lasts, THE chat SHALL show the running indicator of UI stage 3 in the place of the answer, from the submission until the answer arrives.
3. WHEN the run reports a step, THE log SHALL add its row at once, in that run, after the rows already shown.
4. THE answer SHALL arrive only after the run has reported its last step and its end. IT SHALL take the indicator's place whole, at once, as in UI stage 3; no part of it SHALL be shown before the rest.
5. WHEN the run ends, THE log SHALL add the run's end line, and SHALL keep the run, with its lines and rows, until the page is reloaded or 4.9 drops it.
6. THE log SHALL hold every run of the page that 4.9 has not dropped, in the order the runs started, each with its own lines and rows only.
7. WHEN the access level changes while a run lasts, THE run SHALL keep the access level it was submitted with, and its steps and answer SHALL NOT change.
8. WHEN the page is reloaded, THE conversation and THE log SHALL be empty. THE page SHALL store nothing in the browser: no `localStorage`, `sessionStorage`, IndexedDB or cookie.
9. THE log SHALL hold at most 500 lines. WHEN a line is added and the log then holds more than 500, THE log SHALL drop its oldest runs, whole and oldest first, until it holds 500 lines or fewer. No part of a run SHALL be dropped while the rest of it stays, and the run being reported SHALL NOT be dropped.
10. A line of the log SHALL be counted as the glossary says: a start line, a run's line of 3.6, a row or an end line, each once, however the screen wraps it; the heading is not counted. THE cap and the count SHALL belong to the owner of the log's state; THE log's component SHALL drop nothing.

## Requirement 5: The boundary of the run

**User story:** As the engineer, I want the log to show what the run reports, through the boundary of UI stage 3, so that UI stage 5 puts the server's stream in the stand-in's place without touching the chat or the log.

#### Acceptance criteria

1. EACH submitted question SHALL start exactly one run of the stand-in, and that one run SHALL give its start, its steps, its end and the answer.
2. THE runtime SHALL keep owning the messages: no React state, store or module of ours SHALL hold the list of messages. THE messages SHALL hold no step.
3. THE log's component SHALL hold no sample value and no text about samples, and SHALL start no timer: no `setTimeout`, `setInterval` or `requestAnimationFrame`. THE owner of the log's state SHALL start no timer either. THE stand-in SHALL be the only module of ours that waits.
4. THE log's state SHALL have one owner, named by the design, which takes the run's reports and from which the log's component reads the runs. THE design SHALL show, from assistant-ui's documentation, that the run reports its steps while the runtime keeps its running state, and that the answer still arrives as one message.
5. THE runtime module SHALL be the only module that imports the stand-in. No presentation component SHALL import the stand-in or the runtime's adapter to it.
6. THE types of a step and of the run's reports SHALL be TypeScript types in the contract, beside `QueryRequest` and `QueryAnswer`, named by the design.
7. THE design SHALL state the result for UI stage 5 only, and SHALL list no file for it: the server's HTTP/SSE stream takes the stand-in's place; the chat's and the log's presentation components do not change; existing modules are extended rather than rewritten wherever that is possible.
8. THE stage SHALL add no layer of UI stage 5: no HTTP client, no API module, no type of the server's events, no proxy.
9. THE runs SHALL be numbered by the owner of the log's state, in the order their starts are reported, from 1 after each opening of the page. A run's number SHALL count the starts since the page opened, not the runs kept: WHEN 4.9 has dropped runs, the next run still takes the next number, and no number is given twice. THE log's component SHALL show the number it is given (decision `run-numbering`, answer A, with the engineer's word).

## Requirement 6: The chat of UI stage 3

**User story:** As a visitor, I want the chat to work as before, so that the log adds to it and takes nothing away.

#### Acceptance criteria

1. Requirements 1, 3, 4, 5, 8 and 9 of [`.kiro/specs/ui-stage-3-chat-on-a-stand-in/requirements.md`](../ui-stage-3-chat-on-a-stand-in/requirements.md) SHALL still hold: submitting and the access level, independent questions one after another, the conversation within the page, the running indicator, the Markdown answer with its citations and the separate sources list, and no second question while one runs.
2. UI stage 3's Requirement 6.4, one fixed wait before the answer, SHALL be replaced by the waits of Requirement 3.4 of this stage; its other criteria of Requirements 6 and 7 SHALL hold as Requirements 3 and 5 of this stage restate them.
3. THE answer SHALL NOT be generated or shown word by word.

## Requirement 7: Dependencies

**User story:** As the engineer, I want every new package pinned and justified, so that every install gives the same page and nothing of a later stage slips in.

#### Acceptance criteria

1. EVERY entry of `dependencies` and `devDependencies` in `package.json` SHALL stay an exact version. `package-lock.json` SHALL be the resolution that `npm ci` installs, and SHALL be tracked. No install SHALL use `--force` or `--legacy-peer-deps`. AFTER the install, `npm ls --all` in `src/ui/` SHALL exit with 0.
2. EACH new direct dependency SHALL serve a requirement of this stage; THE design SHALL list each one with that requirement. WHEN an installer adds a package that the page does not use, THE design SHALL name it and SHALL bring keeping or removing it to the engineer.
3. No package of a later stage, and none the stage does not need, SHALL be installed: no `eventsource-parser`, Vercel AI SDK (`ai`, `@ai-sdk/*`), `@assistant-ui/react-ai-sdk`, assistant-ui cloud package, LLM provider SDK, router, state library, HTTP client or test framework.
4. EVERY command-line tool the build runs from the registry, such as the shadcn/ui CLI, SHALL run at an exact version named in the design, never `latest`.
5. No dependency SHALL come from Kiro Crew, the Crew App SDK, the Crew Gateway or crew-sdk-chat-lab, and none SHALL point to a path outside `src/ui/`.

## Requirement 8: Development commands and `vite.config.ts`

**User story:** As the engineer, I want the commands of UI stage 3 to work as before and without the warning about `vite.config.ts`, so that I set up, run and build the page the same way and see only warnings that matter.

#### Acceptance criteria

1. `make ui-setup`, `make dev` and `make build` SHALL keep their recipes; the `Makefile` SHALL NOT change.
2. `make dev` SHALL serve the page on `http://127.0.0.1:5173`; the dev server's settings in `vite.config.ts` (`host`, `port`, `strictPort`) SHALL NOT change.
3. `make build` SHALL type-check the project and build it into `src/ui/dist/`, and SHALL exit with 0.
4. `make dev` and `make build` SHALL print no warning about `vite.config.ts`. `vite.config.ts` SHALL change only as the design names for this, and its plugins and its `@` alias SHALL resolve as before.
5. AFTER `make ui-setup`, `make build` and a run of `make dev`, `git status` SHALL show no generated file. `.gitignore` SHALL change only WHEN a file generated in this stage is not yet ignored, by one pattern per such file under "# Frontend (src/ui/)".

## Requirement 9: Documentation

**User story:** As the engineer, or an agent new to the project, I want the log, the owner of its state, the sample run and their connection to the run written down, so that UI stage 5 starts from them without reading this spec.

#### Acceptance criteria

1. `docs/PROJECT_MAP.md` SHALL show the actual structure of the frontend project in its tree, without `node_modules/` and `dist/`, and `docs/ui-stages/` with the four stage documents.
2. ITS table SHALL describe each new or changed place with what it holds and its purpose: the log's component, the owner of the log's state with the runs it keeps and their numbers, any installed component, the sample run and the stand-in that plays it, and the runtime module's part in passing the run's reports. THE row of `src/ui/` SHALL name the stage log.
3. THE module that owns the log's state, the module that holds the sample run, and the runtime module SHALL each begin with a comment that says what it owns, who reads it, and, where it applies, what UI stage 5 replaces (carried over from UI stage 3's decision `docs-place`, answer A). No new document SHALL be added for them.
4. THE map SHALL list no place of a later stage.
5. `README.md`, `docs/UI_BRIEF.md`, `docs/HOMEWORK_BRIEF.md` and the stage documents SHALL NOT change. A mismatch the build finds in them SHALL be reported with its line and a proposed wording, such as section 9 of `docs/UI_BRIEF.md` ("UI stage 4 is next").

## Requirement 10: The change set

**User story:** As the engineer, I want this stage to change the frontend and the map only, so that the RAG, its commands, its eval and its settings work as before.

#### Acceptance criteria

1. THE change set SHALL be: the new and changed files of the frontend project under `src/ui/`; `docs/PROJECT_MAP.md`; `.gitignore`, only under Requirement 8.5; and this spec's own files.
2. No file under `src/rag_advanced/`, `tests/`, `evals/`, `scripts/`, `data/`, `devenv/`, `.agents/`, `.claude/` or `.kiro/steering/` SHALL change; nor `settings.toml`, `pyproject.toml`, `uv.lock`, the `Makefile`, `README.md`, any `CLAUDE.md` (`src/ui/CLAUDE.md` included), `docs/UI_BRIEF.md`, `docs/HOMEWORK_BRIEF.md`, `docs/ENGINEERING_CASE_STUDY.md`, the stage documents, the homework specs or the specs of UI stages 1 to 3.
3. THE build SHALL call no model, run no command against Weaviate or Docker, read no `.env`, and make no commit or push. IT SHALL install packages only into `src/ui/node_modules/`.
4. `uv run pytest` SHALL pass as before the build, with the same count of passed tests.
5. THE files that were untracked before the build ("Files outside this stage") SHALL stay as they are, and the check of the change set SHALL list them apart.

## Requirement 11: Acceptance

**User story:** As the engineer, I want each item of the stage's "Done when" checked, so that I can accept the stage and start UI stage 5.

#### Acceptance criteria

1. EACH item of the stage's "Done when" SHALL be met by the requirements and checked as follows. The checks marked "browser" are made by the engineer, as 11.2 says.

   | Done when | Requirements | Check |
   | --- | --- | --- |
   | 1. Starts with `make dev` at `http://127.0.0.1:5173` | 8.1, 8.2 | the listening address shown by `lsof`; `curl http://127.0.0.1:5173/` returns `index.html` with `<title>NovaOps RAG</title>` |
   | 2. The stage log below the composer, in the IntelliJ Light theme | 1.1, 1.9, 1.10, 2 | the installed items and their files listed; the theme file unchanged; the searches of 2.2; browser: the log below the composer, headed "Stage log", in the theme's colours |
   | 3. A question starts one sample run | 5.1 | the runtime module's code quoted: one call of the stand-in per question; browser: one numbered run per question |
   | 4. The running indicator stays during the run | 4.2 | browser: the indicator in the answer's place while the rows appear |
   | 5. Rows appear one by one, not all at once | 1.2, 3.4, 4.3 | the waits quoted from the sample run; browser: the rows appear one after another |
   | 6. Each row shows the name, the sample duration and the completion indicator | 1.3 | browser: each of the six rows |
   | 7. The steps follow the pipeline's order | 3.1, 3.2 | the sample run's names and order compared with the lines of `create_query_pipeline` quoted in the design |
   | 8. The cited answer only after all steps | 4.4 | browser: the answer arrives after the last row, whole |
   | 9. The log scrolls apart from the chat | 1.5 to 1.7 | browser: with more lines than the log can show, the log scrolls and the message list does not move, and the reverse |
   | 10. The log stays after the answer | 4.5 | browser |
   | 11. Another question adds a new numbered run below the earlier ones, with its start line, steps and end line; the earlier runs stay | 1.2, 1.11 to 1.13, 4.1, 4.5, 4.6, 5.9 | browser: run 2 below run 1, with its start line, its rows and its end line; run 1 unchanged; the access level and the question of each start line as submitted |
   | 12. Earlier messages stay; no second question while one runs | 6.1 | browser: three questions, with both access levels, each answered once, in order; the send button and Enter during a run do nothing |
   | 13. A reload empties the conversation and the log | 4.8 | browser; a search of `src/ui/src/` for `localStorage`, `sessionStorage`, `indexedDB` and `document.cookie` finds nothing |
   | 14. The stand-in can be replaced by HTTP/SSE without changing the chat's or the log's presentation components | 5 | a search of `src/ui/src/` for imports of the stand-in finds the runtime module only; a search of the log's component and its state's owner for timers finds none; the design's note on UI stage 5 |
   | 15. Works without FastAPI, Weaviate, Kiro Crew or a model | 3.9, 7.3, 7.5 | the search of 3.9 finds nothing; `package.json` holds none of 7.3 and 7.5; browser: every request goes to `127.0.0.1:5173` |
   | 16. TypeScript verification and `make build` succeed | 7.1, 8.3, 8.4 | `make build` exits with 0 and prints no warning about `vite.config.ts`; `npm ls --all` exits with 0 |
   | 17. The Python regression tests pass | 10.4 | `uv run pytest` before and after, the counts compared |
   | 18. The log, the sample run and their connection documented | 9 | the new rows of `docs/PROJECT_MAP.md` and the head comments of 9.3 quoted |

2. THE browser checks SHALL be made by the engineer in their own browser (carried over from UI stage 3's decision `browser-check`, answer A). THE build SHALL first pass every check of 11.1 that needs no browser; THEN it SHALL start `make dev`, and SHALL stop and ask the engineer to open `http://127.0.0.1:5173` and go through a checklist that the tasks give, one line per check marked "browser" in 11.1, together with: the line of 3.6 below each start line; the empty log when the page opens (1.8); the newest line or row scrolled into view (1.7); scrolling back to the first run and comparing the runs (the stage's user experience, item 7); a question holding Markdown characters, which reads as typed in its start line (1.11); the access level changed during a run (4.7); and a console with no error. THE report SHALL record the engineer's answer for each line, and SHALL NOT claim a check that the engineer did not report. THE build SHALL use no browser of its own and add no browser tool.
3. THE cap of 4.9 and 4.10 and the numbers of 5.9 after a drop, which no item of "Done when" names, SHALL be checked as the design names, with the runs it takes to pass 500 lines; THE report SHALL quote the result.
4. THE final report SHALL follow "Required report" of the Implementation Agent Rules, SHALL give the full path of every file written, changed or removed, and SHALL list any problem outside this stage that the build finds, the chunk-size warning of `make build` among them, without fixing it.

## Non-functional requirements

1. **Cost.** No model call and no paid service. The npm packages and the registry items come from the public npm registry and the public registries of `components.json`, at no charge; the size of `src/ui/node_modules/` is reported.
2. **Reproducibility.** Exact versions in `package.json`, the resolution in `package-lock.json`, and an exact version of each command-line tool the build runs.
3. **One owner per concept.** The messages in the runtime; the runs of the log, their numbers, the count of lines and the cap of 500 in the one owner of the log's state that the design names; the sample run in one record; the waits in the stand-in; the step and report types in the contract; the colour values in the theme file; the places in `docs/PROJECT_MAP.md`.
4. **Accessibility.** The log is a labelled region, its runs a list and the rows of each run a list; the completion indicator has a text alternative; the log can be scrolled with the keyboard.
5. **Local only.** The dev server listens on `127.0.0.1` only; the page requests nothing outside its own origin.
6. **Secrets.** The build reads no `.env` and prints no secret; the frontend holds no key.
7. **Style.** The new and changed texts are in English, in the plain style of the existing documents: short sentences, names in backticks.
