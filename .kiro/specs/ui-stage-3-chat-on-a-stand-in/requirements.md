# Requirements: UI stage 3, Chat on a stand-in

## Introduction

[`docs/ui-stages/ui-stage-3-chat-on-a-stand-in.md`](../../../docs/ui-stages/ui-stage-3-chat-on-a-stand-in.md), "Objective": "Implement a working standalone Chat UI using the original assistant-ui components and a browser-side stand-in. By the end of Stage 3, the user must be able to enter a question, select an access level, submit the question, observe the running state and receive a sample cited answer. The complete interaction must work in the browser without a backend."

The stage document is the one source of these requirements ([`.kiro/steering/specs-from-stages.md`](../../steering/specs-from-stages.md), rule 2). [`docs/UI_BRIEF.md`](../../../docs/UI_BRIEF.md) is background: section 4.1 (the screen), section 4.4 (the stack) and section 5, item 3: "The chat and the composer with the access level; a stand-in in the browser answers with a sample: the running indicator, then a sample cited answer."

The previous stage is accepted (rule 5): UI stage 2 is commit `46c191c`; its last task records the engineer's browser report; `docs/UI_BRIEF.md`, section 9, says "UI stage 2 is done; UI stage 3 is next."

The stage asks for research findings, a design, tasks and a verification plan. The research findings, with every version, and the verification plan are in `design.md`; these requirements name no version.

### What the repository holds today

Read on 2026-12-07, at commit `479aed8`:

- **`src/ui/`** tracks `.npmrc`, `CLAUDE.md`, `components.json`, `index.html`, `package.json`, `package-lock.json`, the three `tsconfig` files, `vite.config.ts`, and under `src/`: `main.tsx`, `App.tsx`, `index.css`, `intellij-light-theme.css` and `lib/utils.ts`. `App.tsx` draws one heading, "NovaOps RAG". There is no component folder.
- **`src/ui/components.json`** has the style `radix-nova`, the base colour `neutral`, CSS variables, the aliases `@/components`, `@/components/ui`, `@/lib`, `@/lib/utils` and `@/hooks`, and the registry `"@assistant-ui": "https://r.assistant-ui.com/styles/{style}/{name}.json"`.
- **`src/ui/package.json`** has `@assistant-ui/react`, `@tailwindcss/vite`, `class-variance-authority`, `cn`, `lucide-react`, `radix-ui`, `react`, `react-dom`, `shadcn`, `tailwindcss` and `tw-animate-css`, and six development packages, all at exact versions. It has no Markdown package and no test framework.
- **`src/ui/vite.config.ts`** sets the dev server to `127.0.0.1`, port `5173`, `strictPort: true`.
- **The `Makefile`** has `ui-setup`, `dev` and `build`; `dev` and `build` stop when the packages are not installed.
- **`docs/PROJECT_MAP.md`** shows `src/ui/` as UI stage 2 left it, with the row "today an empty page titled "NovaOps RAG"", and `docs/ui-stages/` with the documents of UI stages 1 and 2. The stage 3 document, added in commit `479aed8`, is not in the tree.
- **`docs/UI_BRIEF.md`**, sections 4.2 and 8, says that assistant-ui's Vite example `examples/with-react-router` reads a backend's SSE stream "through `useExternalStoreRuntime` and `eventsource-parser`".
- **The registry's Thread component**, `https://r.assistant-ui.com/styles/radix-nova/thread.json` (read 2026-12-07): "Chat container with message list, composer, auto scroll, and accessibility built in." It depends on `@assistant-ui/react@^0.15.38` and `lucide-react`, and needs shadcn/ui's `button` and `skeleton` and nine items of assistant-ui's registry: `attachment`, `file`, `follow-up-suggestions`, `image`, `markdown-text`, `reasoning`, `tooltip-icon-button`, `tool-fallback` and `tool-group`. Its code holds, besides the message list and the composer: the actions copy, edit, reload, refresh run, resume, export to Markdown, positive and negative feedback, and a "more" menu; a branch picker; attachments and a drop zone in the composer; a cancel button; dictation; suggestions; "load earlier"; scroll to bottom; the displays of reasoning and of tool calls; and an error display.
- **The citation format of the query pipeline.** The answering instructions in `settings.toml`, `[query.answering]`, ask the model to put "after each fact … the name of the document it came from in square brackets, exactly as the name is written in the header line of that document"; the header line names the chunk's source, `<corpus>/<file>`, as in `[handbook/severance.md]` in the answers of `evals/results/v2/prompt-0.2.0/`. `CitationProcessorHandler` reads every name in square brackets (one pair may hold several names, separated by `,` or `;`); `Citations.sources` holds each cited source once, "in the order of first citation". The command `query` prints the answer, then "Sources:" below it.
- **`data/handbook/`** holds 15 documents; their audience is `all`, so both access levels may read them.
- **Files outside this stage.** The working tree holds untracked files: a `STOP` file in eight homework spec folders (`stage-1`, `stage-4`, `stage-6` to `stage-11`) and in `.kiro/specs/ui-stage-2-frontend-foundation/`, and `.kiro/specs/store-in-each-chunk-the/`.
- **Python tests.** UI stage 2 recorded `709 passed, 32 deselected` for `uv run pytest` on 2026-12-07; the build records its own count before it changes anything.

### Decisions

The stage asks to present unresolved decisions to the engineer. Five change these requirements. The engineer answered all five; the requirements below follow the answers.

1. **`thread-extras`: what of the registry's Thread stays.** The Thread brings controls that the stage puts out of scope (editing, regeneration, cancellation, attachments) and controls that have no function on this page (dictation, feedback, export, suggestions, "load earlier", reasoning and tool displays). Some of them, such as edit, reload and cancel, work whenever the chosen runtime supports them; the design's research says which do. Options:
   - **A (recommended):** our copy of the Thread is trimmed: every control that the stage puts out of scope or that has no function here is removed, with the files that nothing imports after that; the copy action and scroll to bottom, which work and which the stage does not exclude, stay as supplied (Requirements 1.4, 1.5).
   - **B:** trimmed to the list of the stage's Requirement 1 only: the copy action is removed too.
   - **C:** the Thread stays whole, as supplied; the out-of-scope controls stay and work where the runtime supports them.

   **Answered A by the engineer.**
2. **`access-default`: the access level when the page opens.** The stage lists "Selects an access level" as a step and gives no default. Options:
   - **A (recommended):** `employee` is selected when the page opens, the lesser access, as the pipeline fails closed; the choice stays for the next question until the page is reloaded (Requirement 3.2).
   - **B:** nothing is selected; the composer does not submit until a value is chosen; the choice then stays.
   - **C:** `employee` is selected when the page opens and again after each question.

   **Answered A by the engineer.**
3. **`docs-place`: where the runtime, the components and the stand-in are documented.** The stage asks to "document the installed assistant-ui components, selected runtime and stand-in integration" and, apart from that, to update `docs/PROJECT_MAP.md`; it names no file for the first. `docs/PROJECT_MAP.md` is "the only description of the project structure". Options:
   - **A (recommended):** `docs/PROJECT_MAP.md`, in the rows of the new places: what each installed component holds, the runtime module with the runtime it uses, the stand-in and its boundary; and a comment at the top of the runtime module saying which runtime it is, how the access level reaches the stand-in and what UI stage 5 replaces. No new document (Requirements 12.2, 12.3).
   - **B:** a new document, `docs/UI_FRONTEND.md`, linked from `docs/PROJECT_MAP.md`.
   - **C:** the engineer adds a section to `docs/UI_BRIEF.md` before the build, and the build checks that it is there.

   **Answered A by the engineer.**
4. **`sample-shape`: what the sample answer says.** The stage asks for a deterministic sample with text, Markdown, a list and citations, "clearly identifiable as demonstration data", and that the stand-in "receives the submitted question and the selected access level". Options:
   - **A (recommended):** one sample answer for both access levels. Its first line says it is a demonstration written by the stand-in in the browser, with no RAG run, and names the access level and the question it received; the rest is the same for every question. It cites files of `data/handbook/` only, which both access levels may read (Requirement 8).
   - **B:** one sample answer per access level: the employee's cites handbook files only, the manager's also a file of `data/manager_playbook/`.

   **Answered A by the engineer, with one change:** "The sample answer is one fixed text; its facts are not checked against the files of data/." The draft's criterion that every fact of the sample be in the file it cites is removed.
5. **`browser-check`: who checks the drawn chat.** Items 2 to 10 of "Done when" need a browser. Options, as in UI stage 2:
   - **A (recommended):** the build first passes every check that needs no browser; then the engineer opens `http://127.0.0.1:5173` in their own browser and goes through the checklist of Requirement 14.2.
   - **B:** the agent checks through Kiro Crew's dashboard browser and adds screenshots to the report. That browser refuses a loopback address until the engineer adds `127.0.0.1:5173` under Settings → Browser → Local preview origins.
   - **C:** the build drives a headless browser by a script (Playwright through `npx`, at an exact version, outside `package.json`), which downloads a browser build.

   **Answered A by the engineer.**

### How the stage is read

- **"The assistant-ui runtime owns the chat messages."** No React state, store or module of ours keeps the list of messages; the runtime keeps them and the components read them from it (Requirement 1.3). A runtime whose messages live in the application's state, such as `useExternalStoreRuntime`, which `docs/UI_BRIEF.md` names for the official example, does not meet this. The brief is background; the stage decides. WHEN the design's research finds no runtime that both owns the messages and can take the HTTP/SSE answer of UI stage 5, the design brings it to the engineer.
- **"Out of Scope"** means that the page does not offer it, not only that this stage writes no code for it: a supplied control that edits, regenerates, cancels or attaches is a control the page offers (decision `thread-extras`).
- **"A visible running state"** is a fixed wait of the stand-in, long enough to see the indicator: from 1 to 3 seconds, the value named by the design (Requirement 6.4).
- **"Deterministic"**: the same question and access level give the same answer, character for character.
- **"Source citations" and "the cited sources are displayed separately below the answer"**: the names are `<corpus>/<file>`, as the pipeline's answers write them; the list below the answer shows the names only. The command `query` also prints each source's date and the start of its chunks; the stage does not ask for them.
- **The heading and the title.** The document title "NovaOps RAG" and the heading of UI stage 2 stay; the chat comes below the heading.
- **The two access levels** are the stage's values, `employee` and `manager`. In the pipeline, the keys of `[access]` in `settings.toml` own them; the page cannot read that file before UI stage 5, so the frontend writes the two values once, in one place (Requirement 3.7). From UI stage 5, the server refuses another value with `access denied`.
- **No test framework.** "Done when" asks for TypeScript verification and `make build`; the Implementation Agent Rules ask for no new checking infrastructure. The behaviour is checked in the browser (decision `browser-check`) and by searches of the sources (Requirement 14).

### Left to the design

These are design questions; where one needs the engineer, the design brings it as a decision:

- the runtime, from the runtimes assistant-ui documents, and the mechanism that carries the access level with a question, each with its official source (the stage's "Research");
- how a backend's HTTP/SSE answer would reach the chosen runtime in UI stage 5, from assistant-ui's documentation and `examples/with-react-router`;
- the registry items to install, the files they add, and which of them stay (decision `thread-extras`);
- the Markdown integration and its packages;
- the shadcn/ui component of the access-level selector;
- how the sources list is carried with the answer and drawn below it;
- the text of the sample answer;
- the wait of the stand-in;
- the version of every new package and of the shadcn/ui CLI;
- any colour class or variable of a supplied component that the theme does not cover (Requirements 2.1, 2.2).

### Scope

In scope:

- the chat in `src/ui/`: assistant-ui's components from its registry and the shadcn/ui components they need, the assistant-ui runtime, the access-level selector, the sources list, the stand-in and the module that connects it to the runtime;
- the packages these need, pinned;
- `docs/PROJECT_MAP.md`, and the documentation of decision `docs-place`;
- the checks of the change set, `make build` and `uv run pytest`.

Out of scope:

- everything in the stage's "Out of Scope": the stage log and the pipeline trace, FastAPI, HTTP and SSE, WebSockets, a real RAG run, token streaming, conversational RAG and memory, persistent history, several chat sessions, editing and regeneration, cancellation, authentication and authorization, RAG parameters other than the access level, document upload and attachments;
- an error display for a refused or failed run (`docs/UI_BRIEF.md`, OQ-2, UI stage 5);
- the `/api` proxy, the server's event format, `eventsource-parser`;
- a dark theme or a theme switcher;
- every file under `src/rag_advanced/`, `tests/`, `evals/`, and the Python setup;
- `docs/UI_BRIEF.md`, `docs/HOMEWORK_BRIEF.md`, `README.md` and the stage documents: a mismatch is reported, not edited;
- any commit or push, any model call, any database operation, any install outside `src/ui/node_modules/`.

## Glossary

- **Stage document**: `docs/ui-stages/ui-stage-3-chat-on-a-stand-in.md`.
- **Frontend project**: the npm project in `src/ui/`.
- **Thread**: assistant-ui's chat component from its registry, item `thread`, with the message list and the composer.
- **Chat**: what the page shows below the heading: the message list and the composer with the access-level selector.
- **Runtime**: the assistant-ui runtime that holds the messages and runs a request.
- **Request**: one submitted question with the access level selected when it was submitted.
- **Stand-in**: the module of ours that takes a request and returns the sample answer, in the browser, in place of the server of UI stage 5.
- **Runtime module**: the one module of ours that creates the runtime and connects it to the stand-in.
- **Presentation components**: the components that draw the chat: the installed assistant-ui and shadcn/ui components, the access-level selector, the sources list and `App.tsx`.
- **Sample answer**: what the stand-in returns: the answer text in Markdown and its sources.
- **Sources list**: the names of the cited sources, drawn below the answer text.
- **Theme file**: `src/ui/src/intellij-light-theme.css`.
- **Ordinary Python tests**: `uv run pytest`, which leaves out the `integration` and `weaviate` markers.
- **Change set**: every file this stage adds, changes or deletes against commit `479aed8`, apart from `src/ui/node_modules/` and `src/ui/dist/`.

## Requirement 1: The chat

**User story:** As a visitor, I want a chat with the composer at the bottom, so that I ask the NovaOps assistant a question the way I would in any chat.

#### Acceptance criteria

1. THE page SHALL show the heading "NovaOps RAG" and, below it, the chat: the message list, and the composer at the bottom. THE document title SHALL stay "NovaOps RAG".
2. THE chat SHALL be built from assistant-ui's components, installed from the `@assistant-ui` registry of `components.json` through the shadcn/ui CLI, and from the shadcn/ui components they need. No standard UI component SHALL be written by hand. THE design SHALL list each installed item with the files it adds.
3. THE runtime SHALL own the messages: no React state, store or module of ours SHALL hold the list of messages ("How the stage is read").
4. THE chat SHALL offer no control to edit a message, regenerate or refresh an answer, switch between branches, stop a run, attach or drop a file, dictate, give feedback, export, or load earlier messages, and SHALL show no suggested question. THE copy action of an answer and scroll to bottom SHALL stay as supplied (decision `thread-extras`, answer A).
5. THE project SHALL hold no component file that the page does not use: a file that an installer adds and that nothing imports after 1.4 is removed. THE design SHALL name each.
6. `components.json` SHALL keep its style, base colour, CSS-variable setting, aliases and `@assistant-ui` registry; the Radix-based configuration of UI stage 2 stays.
7. WHEN the conversation is longer than the window, THE message list SHALL scroll and the composer SHALL stay in view at the bottom. WHEN a question is submitted, and WHEN its answer arrives, THE newest message SHALL be scrolled into view.

## Requirement 2: The look

**User story:** As the engineer, I want the chat in the IntelliJ Light colours of UI stage 2, so that the page keeps one look.

#### Acceptance criteria

1. THE chat SHALL take its colours from the theme's variables. THE theme file SHALL NOT change; WHEN an installed component uses a CSS variable that the theme file does not define, THE design SHALL name it and SHALL bring its mapping to the engineer.
2. No file of ours outside the theme file SHALL hold a colour literal (hex, `rgb()`, `hsl()`, `oklch()` or a colour name). The modules written in this stage SHALL use no colour class of Tailwind's own palette (such as `text-red-500`). In a supplied component, a colour class of Tailwind's palette SHALL take the theme's colour where the theme has a matching one, as the error display takes `destructive`; where it has none, the supplied class SHALL stay, and is neither brought to the engineer nor a reason to stop the build (decision `palette-classes`).
3. THE page SHALL keep one light theme: nothing sets a `.dark` class, and there is no theme switcher; the `dark:` classes of supplied components stay inert, as the design of UI stage 2 reads them.
4. No font file and no font package SHALL be added.

## Requirement 3: The access level

**User story:** As a visitor, I want to pick the access level beside the question, so that I ask as an employee or as a manager.

#### Acceptance criteria

1. THE composer area SHALL hold a selector labelled "Access level" with exactly two values, shown as written: `employee` and `manager`.
2. WHEN the page opens, `employee` SHALL be selected. THE choice SHALL stay as the visitor left it for the next question, until the page is reloaded (decision `access-default`, answer A).
3. THE selector SHALL be a shadcn/ui component installed through the shadcn/ui CLI.
4. WHEN a question is submitted, THE access level selected at that moment SHALL go with it to the stand-in, through a mechanism that assistant-ui supports for the parameters of a run. THE design SHALL name the mechanism with its source.
5. WHEN the selection changes while a request runs, THE running request SHALL keep the access level it was submitted with.
6. THE access level SHALL be a parameter of the request, not authentication: the page SHALL have no sign-in, no user identity and no stored role.
7. THE two values SHALL be written once in the frontend, in one place named by the design; the selector and the request take them from there.

## Requirement 4: Submitting and the conversation

**User story:** As a visitor, I want to ask one question after another and see them all, so that I can compare the answers.

#### Acceptance criteria

1. THE composer SHALL submit the question by its send button and by Enter.
2. WHEN the question is empty or holds only whitespace, THE composer SHALL NOT submit it.
3. WHEN a question is submitted, IT SHALL appear in the conversation as the visitor's message, and the composer's input SHALL be empty.
4. WHILE a request runs, THE composer SHALL NOT submit another question, neither by the send button nor by Enter. THE chat SHALL offer no control that stops the running request.
5. WHEN the request ends, THE composer SHALL submit the next question.
6. EACH submitted question SHALL get exactly one answer, placed right after it.
7. THE previous questions and answers SHALL stay in the conversation, in the order they were asked.
8. EACH question SHALL be an independent request: the stand-in SHALL receive only the newest question and its access level, and the earlier messages SHALL NOT change its answer.
9. WHEN the page is reloaded, THE conversation SHALL be empty. THE page SHALL store nothing in the browser: no `localStorage`, `sessionStorage`, IndexedDB or cookie.

## Requirement 5: The running indicator

**User story:** As a visitor, I want to see that my question is being answered, so that I never face an empty screen.

#### Acceptance criteria

1. WHILE a request runs, THE chat SHALL show a running indicator in the place where the answer will appear, from the submission until the answer arrives.
2. THE indicator SHALL be the one supplied with assistant-ui's components.
3. WHEN the answer arrives, IT SHALL take the indicator's place.

## Requirement 6: The stand-in

**User story:** As the engineer, I want a stand-in in the browser that answers like the pipeline will, so that the chat works now, with no server and no model.

#### Acceptance criteria

1. THE stand-in SHALL be one module of ours under `src/ui/src/`. IT SHALL take a request, the question and the access level, and return the sample answer: the answer text in Markdown and the sources.
2. THE stand-in SHALL call no backend, model or network. THE sources of the frontend SHALL call no `fetch`, `XMLHttpRequest`, `WebSocket`, `EventSource` or `navigator.sendBeacon`, and SHALL name no URL that the page requests.
3. THE sample answer SHALL be deterministic: for the same question and access level, the same text and sources; no random value, clock or counter goes into it.
4. THE stand-in SHALL wait a fixed time before it returns the answer, set in one place in its module. THE design SHALL name the value, from 1 to 3 seconds.
5. THE stand-in SHALL always answer. A refused request or a failed run is UI stage 5's (`docs/UI_BRIEF.md`, OQ-2).
6. THE stand-in SHALL return the answer whole, at once: no part of it SHALL be returned before the rest.

## Requirement 7: The boundary of the stand-in

**User story:** As the engineer, I want the stand-in behind one boundary, so that UI stage 5 puts the server's HTTP/SSE answer in its place without touching the chat.

#### Acceptance criteria

1. THE request and the sample answer SHALL be TypeScript types, named by the design: the request holds the question and the access level; the answer holds the text and the sources.
2. THE runtime module SHALL be the only module that imports the stand-in.
3. No presentation component SHALL import the stand-in or the runtime's adapter to it.
4. THE design SHALL show, from assistant-ui's documentation, that the chosen runtime and mechanism can take a backend's HTTP/SSE answer. THE design SHALL state the result for UI stage 5 only, and SHALL list no file for it: the server's HTTP/SSE answer takes the stand-in's place, the chat presentation components do not change, and existing modules are extended rather than rewritten wherever that is possible.
5. THE stage SHALL add no layer of UI stage 5: no HTTP client, no API module, no type of the server's events, no proxy.

## Requirement 8: The sample answer

**User story:** As a visitor, I want the sample answer to look like a real one and to say plainly that it is not, so that I see what an answer will be and do not take the sample for one.

#### Acceptance criteria

1. THE sample answer SHALL be one fixed text, the same for both access levels and for every question, apart from its first line. THE first line SHALL say that the answer is a demonstration written by the stand-in in the browser and that no RAG pipeline ran, and SHALL name the access level and repeat the question it received (decision `sample-shape`, answer A).
2. THE repeated question SHALL read as the visitor typed it: Markdown characters in it SHALL NOT be applied.
3. THE sample answer SHALL hold ordinary text, Markdown formatting (bold at least), a list, and citations.
4. EACH citation SHALL be a source name, `<corpus>/<file>`, in square brackets after the fact it supports, as the pipeline's answering instructions ask. THE sample SHALL cite at least two sources.
5. THE cited sources SHALL be files of `data/handbook/`, which both access levels may read; no file of `data/manager_playbook/` SHALL be cited (decision `sample-shape`, answer A). The facts of the sample are not checked against the files of `data/` (the engineer's answer).
6. THE sources of the sample answer SHALL be each cited name once, in the order of its first citation, as `Citations.sources` of the query pipeline holds them.

## Requirement 9: The answer on the page

**User story:** As a visitor, I want the answer drawn as formatted text with its sources below it, as the command `query` prints them, so that I see which document says what.

#### Acceptance criteria

1. THE answer text SHALL be drawn as Markdown through assistant-ui's Markdown integration: bold text bold, a list as a list, not as raw characters.
2. THE citations SHALL stay in the answer text as written, with their square brackets, not turned into links.
3. BELOW the answer text, apart from it, THE page SHALL draw the sources list, headed "Sources", one name per line, in the order the stand-in gives them.
4. THE page SHALL NOT read the answer text for citations: the sources come with the answer. In the pipeline, `CitationProcessorHandler` owns that reading.
5. THE answer SHALL appear whole, at once, not word by word.
6. HTML in an answer SHALL NOT be drawn as HTML.

## Requirement 10: Dependencies

**User story:** As the engineer, I want every new package pinned and justified, so that every install gives the same chat and nothing of a later stage slips in.

#### Acceptance criteria

1. EVERY entry of `dependencies` and `devDependencies` in `package.json` SHALL stay an exact version. `package-lock.json` SHALL be the resolution that `npm ci` installs, and SHALL be tracked. No install SHALL use `--force` or `--legacy-peer-deps`. AFTER the install, `npm ls --all` in `src/ui/` SHALL exit with 0.
2. EACH new direct dependency SHALL serve a requirement of this stage; THE design SHALL list each one with that requirement. WHEN an installer adds a package that the page does not use, THE design SHALL name it and SHALL bring keeping or removing it to the engineer.
3. No package of a later stage, and none the stage does not need, SHALL be installed: no `eventsource-parser`, Vercel AI SDK (`ai`, `@ai-sdk/*`), `@assistant-ui/react-ai-sdk`, assistant-ui cloud package, LLM provider SDK, router, state library, HTTP client or test framework.
4. EVERY command-line tool the build runs from the registry, such as the shadcn/ui CLI, SHALL run at an exact version named in the design, never `latest`.
5. No dependency SHALL come from Kiro Crew, the Crew App SDK, the Crew Gateway or crew-sdk-chat-lab, and none SHALL point to a path outside `src/ui/`.

## Requirement 11: Development commands and generated files

**User story:** As the engineer, I want the commands of UI stage 2 to work as before, so that I set up, run and build the page the same way.

#### Acceptance criteria

1. `make ui-setup`, `make dev` and `make build` SHALL keep their recipes; the `Makefile` SHALL NOT change.
2. `make dev` SHALL serve the page on `http://127.0.0.1:5173`, as UI stage 2 set it; the dev server's settings in `vite.config.ts` SHALL NOT change.
3. `make build` SHALL type-check the project and build it into `src/ui/dist/`, and SHALL exit with 0.
4. AFTER `make ui-setup`, `make build` and a run of `make dev`, `git status` SHALL show no generated file. `.gitignore` SHALL change only WHEN a file generated in this stage is not yet ignored, by one pattern per such file under "# Frontend (src/ui/)".

## Requirement 12: Documentation

**User story:** As the engineer, or an agent new to the project, I want the frontend's places, its runtime and the stand-in written down, so that UI stage 4 and UI stage 5 start from them without reading this spec.

#### Acceptance criteria

1. `docs/PROJECT_MAP.md` SHALL show the actual structure of the frontend project in its tree, without `node_modules/` and `dist/`, and `docs/ui-stages/` with the three stage documents.
2. ITS table SHALL describe each new place with what it holds and its purpose: the installed components, the access-level selector, the sources list, the runtime module with the runtime it uses, and the stand-in with its boundary. THE row of `src/ui/` SHALL no longer say "an empty page".
3. THE runtime module SHALL begin with a comment that names the runtime, the mechanism that carries the access level, and what UI stage 5 replaces (decision `docs-place`, answer A). No new document SHALL be added for them.
4. THE map SHALL list no place of a later stage.
5. `README.md`, `docs/UI_BRIEF.md`, `docs/HOMEWORK_BRIEF.md` and the stage documents SHALL NOT change. A mismatch the build finds in them SHALL be reported with its line and a proposed wording, such as section 9 of `docs/UI_BRIEF.md` ("UI stage 3 is next") and its sections 4.2 and 8 if the design chooses another runtime than `useExternalStoreRuntime`.

## Requirement 13: The change set

**User story:** As the engineer, I want this stage to change the frontend and the map only, so that the RAG, its commands, its eval and its settings work as before.

#### Acceptance criteria

1. THE change set SHALL be: the new and changed files of the frontend project under `src/ui/`; `docs/PROJECT_MAP.md`; `.gitignore`, only under Requirement 11.4; and this spec's own files.
2. No file under `src/rag_advanced/`, `tests/`, `evals/`, `scripts/`, `data/`, `devenv/`, `.agents/`, `.claude/` or `.kiro/steering/` SHALL change; nor `settings.toml`, `pyproject.toml`, `uv.lock`, the `Makefile`, `README.md`, any `CLAUDE.md` (`src/ui/CLAUDE.md` included), `docs/UI_BRIEF.md`, `docs/HOMEWORK_BRIEF.md`, `docs/ENGINEERING_CASE_STUDY.md`, the stage documents, the homework specs or the specs of UI stages 1 and 2.
3. THE build SHALL call no model, run no command against Weaviate or Docker, read no `.env`, and make no commit or push. IT SHALL install packages only into `src/ui/node_modules/`.
4. `uv run pytest` SHALL pass as before the build, with the same count of passed tests.
5. THE files that were untracked before the build ("Files outside this stage") SHALL stay as they are, and the check of the change set SHALL list them apart.

## Requirement 14: Acceptance

**User story:** As the engineer, I want each item of the stage's "Done when" checked, so that I can accept the stage and start UI stage 4.

#### Acceptance criteria

1. EACH item of the stage's "Done when" SHALL be met by the requirements and checked as follows. The checks marked "browser" are made by the engineer, as 14.2 says (decision `browser-check`, answer A).

   | Done when | Requirements | Check |
   | --- | --- | --- |
   | 1. Starts with `make dev` at `http://127.0.0.1:5173` | 11.1, 11.2 | the listening address shown by `lsof`; `curl http://127.0.0.1:5173/` returns `index.html` with `<title>NovaOps RAG</title>` |
   | 2. The original assistant-ui chat in the IntelliJ Light theme | 1.1, 1.2, 1.6, 2 | the installed registry items and their files listed; the theme file unchanged; the searches of 2.2; browser: the heading, the chat below it, the composer at the bottom, the theme's background |
   | 3. A question entered and submitted | 4.1 to 4.3 | browser: by the send button and by Enter; an empty question is not submitted |
   | 4. `employee` or `manager` selected | 3.1 to 3.3 | browser: the two values, `employee` selected when the page opens |
   | 5. The stand-in receives the question and the access level | 3.4, 3.5, 8.1, 8.2 | the runtime module's code quoted; browser: the answer names the access level and repeats the question, for each value; a question holding `*` reads as typed |
   | 6. The question appears in the conversation | 4.3 | browser |
   | 7. A running indicator before the answer | 5, 6.4 | the wait quoted from the stand-in module; browser: the indicator in the answer's place, then the answer |
   | 8. The sample answer with Markdown and citations | 8, 9 | the sample's cited names quoted: files of `data/handbook/` only (8.5); browser: bold and the list drawn, the citations in brackets, the sources list below |
   | 9. Several questions and answers stay visible | 4.6, 4.7, 1.7 | browser: three questions, with both access levels, each answered once, in order, the newest scrolled into view |
   | 10. No submission while a request runs | 4.4, 4.5 | browser: the send button and Enter during the wait do nothing; no stop control; the next question is submitted after the answer |
   | 11. The stand-in can be replaced by HTTP/SSE without changing the presentation components | 7 | a search of `src/ui/src/` for imports of the stand-in finds the runtime module only; the design's note on UI stage 5 |
   | 12. Works without FastAPI, Weaviate, Kiro Crew or a model | 6.2, 10.3, 10.5 | the search of 6.2 finds nothing; `package.json` holds none of 10.3 and 10.5; browser: every request goes to `127.0.0.1:5173` |
   | 13. TypeScript verification and `make build` succeed | 10.1, 11.3 | `make build` exits with 0; `npm ls --all` exits with 0 |
   | 14. The Python regression tests pass | 13.4 | `uv run pytest` before and after, the counts compared |
   | 15. The runtime, the structure and the stand-in documented | 12 | the new rows of `docs/PROJECT_MAP.md` and the runtime module's comment quoted |

2. THE browser checks SHALL be made by the engineer in their own browser (decision `browser-check`, answer A). THE build SHALL first pass every check of 14.1 that needs no browser; THEN it SHALL start `make dev`, and SHALL stop and ask the engineer to open `http://127.0.0.1:5173` and go through a checklist that the tasks give, one line per check marked "browser" in 14.1, together with: the access level changed during a run (3.5), the page reloaded (4.9), the copy action and scroll to bottom (1.4), and a console with no error. THE report SHALL record the engineer's answer for each line, and SHALL NOT claim a check that the engineer did not report. THE build SHALL use no browser of its own and add no browser tool.
3. THE final report SHALL follow "Required report" of the Implementation Agent Rules, SHALL give the full path of every file written or changed, and SHALL list any problem outside this stage that the build finds, without fixing it.

## Non-functional requirements

1. **Cost.** No model call and no paid service. The npm packages and the registry items come from the public npm registry and assistant-ui's public registry, at no charge; the size of `src/ui/node_modules/` is reported.
2. **Reproducibility.** Exact versions in `package.json`, the resolution in `package-lock.json`, and an exact version of each command-line tool the build runs.
3. **One owner per concept.** The messages in the runtime; the request and the sample answer in their types (Requirement 7.1); the sample's text and the wait in the stand-in module; the two access levels in one place (Requirement 3.7); the reading of citations in the pipeline, not the page; the colour values in the theme file; the places in `docs/PROJECT_MAP.md`.
4. **Local only.** The dev server listens on `127.0.0.1` only; the page requests nothing outside its own origin.
5. **Secrets.** The build reads no `.env` and prints no secret; the frontend holds no key.
6. **Style.** The new and changed texts are in English, in the plain style of the existing documents: short sentences, names in backticks.
