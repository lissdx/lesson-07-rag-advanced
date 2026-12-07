# Requirements: UI stage 2, Frontend foundation

## Introduction

[`docs/ui-stages/ui-stage-2-frontend-foundation.md`](../../../docs/ui-stages/ui-stage-2-frontend-foundation.md), "Objective": "Establish a working, reproducible frontend foundation for the standalone NovaOps RAG web application. By the end of Stage 2, the application must start in a web browser and display an empty page with the title "NovaOps RAG", using the IntelliJ Light color palette. The frontend development environment, dependency management, styling infrastructure, assistant-ui foundation and production build must be operational. No chat functionality or backend integration is introduced."

The stage document is the one source of these requirements ([`.kiro/steering/specs-from-stages.md`](../../steering/specs-from-stages.md), rule 2). [`docs/UI_BRIEF.md`](../../../docs/UI_BRIEF.md) is background: section 4.4 (the stack), section 4.5 (the look) and section 5, item 2: "The Vite project in `src/ui/` with the stack of 4.4, the IntelliJ Light theme file, assistant-ui installed; `make ui-setup`, `make dev`, `make build`. Done when `make dev` opens an empty page titled "NovaOps RAG" in the look of 4.5 and `make build` passes."

The previous stage is accepted (rule 5): UI stage 1 is commit `7f78e96`, and `docs/UI_BRIEF.md`, section 9, says "UI stage 1 is done (commit `7f78e96`); UI stage 2 is next."

The stage asks for research findings, a design, tasks and a verification plan. The research findings, with every version, and the verification plan are in `design.md`; these requirements name no version.

### What the repository and this machine hold today

Read on 2026-12-07, at commit `e1b88e6`:

- **`src/ui/`** holds one file, `src/ui/CLAUDE.md`.
- **`.gitignore`** ignores `node_modules/` and `*.tsbuildinfo` under "# Frontend (src/ui/)", and `build/` and `dist/`, unanchored, under "# Python"; so `src/ui/dist/` is already ignored. `.env.*` ignores a `src/ui/.env.local`.
- **The `Makefile`** has the targets `setup`, `bootstrap`, `weaviate-up`, `weaviate-ready`, `migrate`, `doctor` and `weaviate-down`; its header comment lists the commands a developer runs. `setup` runs `uv sync` and installs no npm package.
- **`README.md`, "Development"** names the prerequisites "uv, make, curl, and Docker with Compose v2" and holds the table of commands. Its status line says "Not decided: … a user interface over `uv run query`."
- **`docs/PROJECT_MAP.md`** shows `src/ui/` with `CLAUDE.md` only, "today only its rules", and `docs/ui-stages/` with the stage 1 document only.
- **pytest** collects from `tests/` only (`testpaths = ["tests"]` in `pyproject.toml`), so nothing under `src/ui/` enters `uv run pytest`.
- **Files outside this stage.** The working tree holds untracked files: a `STOP` file in eight homework spec folders (`stage-1`, `stage-4`, `stage-6` to `stage-11`) and `.kiro/specs/store-in-each-chunk-the/`.
- **This machine** has Node.js `v26.0.0` and npm `11.12.1`. Whether they meet the required versions is for the design.
- **The palette.** Read from the local checkout `/Users/lissdx/dev/worktrees/kirocrew-ref-d8aee99`, at revision `d8aee993243489b4cbfb5fa4b91151dfbf39d7d3`: lines 627 to 651 of `website/src/styles/theme-palettes.css` are the block `[data-theme="intellij-light"]{…}`. It defines colours of surfaces (`--bg: #eff0f2`, `--bg-elevated`, `--card`, `--panel`), text (`--text`, `--text-strong`, `--muted`, a text colour), borders, the accent (`--accent: #5a8fd4`, `--accent-fg`, `--ring`), states (`--ok`, `--warn`, `--danger: #db3b3b`, `--info`), diffs, JSON highlighting and shadows, and `color-scheme: light`. It has no chart and no sidebar colours. Kiro Crew is under Apache-2.0 (its `LICENSE`); its `NOTICE` begins "KiroCrew / Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved."
- **The official template.** `create-vite` `9.4.0` is the latest on the npm registry (checked 2026-12-07). Its `template-react-ts` holds `index.html`, `vite.config.ts`, `tsconfig.json`, `tsconfig.app.json`, `tsconfig.node.json`, `src/main.tsx`, `src/App.tsx`, `src/index.css`, `src/App.css`, `src/assets/` (three images), `public/` (two icons), `README.md`, `_gitignore` and `_oxlintrc.json`. Its `package.json` takes React `^19.3.1`, Vite `^8.4.0`, `@vitejs/plugin-react` `^6.3.0`, TypeScript `~7.0.2`, `@types/node`, `@types/react`, `@types/react-dom` and the linter `oxlint`, with the scripts `dev`, `build` (`tsc -b && vite build`), `lint` and `preview`. Its versions are ranges; the stage needs exact ones. TypeScript 7 is a new major version: whether the configurations that shadcn/ui and assistant-ui document work with it is a question for the design's research.

### Decisions

The stage asks to report unresolved decisions to the engineer. Three change these requirements. The engineer answered all three; the requirements below follow the answers.

1. **`docs-place`: where the frontend's prerequisites and commands are documented.** The stage asks to document the Node.js and npm versions and the setup and startup commands, and names no file. `docs/UI_BRIEF.md`, section 5, item 8, puts "how to start the page" into the README in UI stage 8. Options:
   - **A (recommended):** `README.md`, "Development": Node.js and npm, with their versions, join the prerequisites, and `make ui-setup`, `make dev` and `make build` join the table of commands, which already lists every command run from the root. The screenshot and the description of the page stay for UI stage 8. The status line "Not decided: … a user interface over `uv run query`" is reported, not changed.
   - **B:** a `src/ui/README.md` of the frontend's own, in place of the template's, holds them; `README.md` does not change until UI stage 8.

   **Answered A by the engineer.**
2. **`linter`: the template's linter.** The official template ships `oxlint`, its configuration `_oxlintrc.json` and a `lint` script. The stage keeps the official structure "wherever appropriate" and allows "only dependencies justified by the current stage"; `docs/UI_BRIEF.md`, section 4.4, has no linter, and no check of the stage uses one. Options:
   - **A (recommended):** remove it; a later stage that wants a linter adds it.
   - **B:** keep it, and add `npm run lint` to the verification.

   **Answered A by the engineer:** `oxlint`, its configuration and the `lint` script are removed (Requirement 1.7).
3. **`browser-check`: who checks the page in a browser.** Done when items 5 and 6 need a browser: React draws the title, and the colours show only on the drawn page. Options:
   - **A (recommended):** the build checks first what needs no browser (Requirement 12); then the engineer opens `http://127.0.0.1:5173` in their own browser and checks the tab title, the heading, the background colour, the console and the network requests, as in crew-sdk-chat-lab's stage 1.
   - **B:** the agent checks through Kiro Crew's dashboard browser and adds a screenshot to the report. That browser refuses a loopback address until the engineer adds `127.0.0.1:5173` under Settings → Browser → Local preview origins.
   - **C:** the build drives a headless browser by a script (Playwright through `npx`, at an exact version, outside `package.json`), which downloads a browser build.

   **Answered A by the engineer:** the engineer checks the page in their own browser after the build's own checks (Requirement 12.2).

### Left to the design

These are design questions; where one needs the engineer, the design brings it as a decision:

- the versions of every package and of the command-line tools, and the required Node.js and npm versions, from official documentation (the stage's "Research");
- the shadcn/ui style and configuration that the chosen assistant-ui version supports;
- the table that maps palette values to the CSS variables (Requirement 4.3);
- how the assistant-ui import is checked (Requirement 5.3);
- how the template is created without touching `src/ui/CLAUDE.md`;
- any package that an official installer adds and this stage does not use (Requirement 2.6).

### Scope

In scope:

- the npm project in `src/ui/`: React, TypeScript, Vite, Tailwind CSS 4, the shadcn/ui infrastructure, the IntelliJ Light theme file, `@assistant-ui/react`, and the empty page;
- `make ui-setup`, `make dev` and `make build` in the root `Makefile`;
- the documentation of the frontend in `docs/PROJECT_MAP.md` and in `README.md`, "Development" (decision `docs-place`, answer A);
- `.gitignore`, only if a generated file is not yet ignored (Requirement 9.3);
- the checks of the change set and `uv run pytest`.

Out of scope:

- everything in the stage's "Out of Scope": the chat UI, the chat runtime, the composer, the message history, a sample conversation, the access level, Markdown rendering, the stage log, the FastAPI server, API contracts, an HTTP client, SSE and WebSockets, the RAG pipeline, authentication, state libraries, vendoring of Crew components or assets, deployment;
- the `/api` proxy and backend connectivity (UI stage 5);
- a dark theme or a theme switcher;
- any shadcn/ui or assistant-ui component: they come with the chat of UI stage 3;
- every file under `src/rag_advanced/`, `tests/`, `evals/`, and the Python setup;
- `docs/UI_BRIEF.md`, `docs/HOMEWORK_BRIEF.md` and the stage documents: the engineer's; a mismatch is reported, not edited;
- any commit or push, any model call, any database operation, any install outside `src/ui/node_modules/`.

## Glossary

- **Stage document**: `docs/ui-stages/ui-stage-2-frontend-foundation.md`.
- **Frontend project**: the npm project in `src/ui/`, with its own `package.json` and `package-lock.json`.
- **Official template**: the `react-ts` template of `create-vite`, Vite's official project scaffold.
- **Palette**: lines 627 to 651 of `website/src/styles/theme-palettes.css` of Kiro Crew at revision `d8aee993243489b4cbfb5fa4b91151dfbf39d7d3`, the block `[data-theme="intellij-light"]`.
- **Theme file**: the one CSS file of ours that holds the colour values taken from the palette.
- **CSS entry point**: the stylesheet that the template's `src/main.tsx` imports, `src/index.css`.
- **shadcn/ui infrastructure**: what shadcn/ui's official installation for Vite sets up and assistant-ui's components build on: `components.json`, the class-merging helper `cn`, the import alias, and the CSS variables (`--background`, `--foreground`, `--muted`, …).
- **assistant-ui foundation**: the package `@assistant-ui/react`, installed and configured, with no runtime and no component.
- **Dev server**: the Vite development server that `make dev` starts.
- **Ordinary Python tests**: `uv run pytest`, which leaves out the `integration` and `weaviate` markers.
- **Change set**: every file this stage adds, changes or deletes against commit `e1b88e6`, apart from `src/ui/node_modules/` and `src/ui/dist/`.

## Requirement 1: The frontend project

**User story:** As the engineer, I want an npm project of its own in `src/ui/`, on the official structure of Vite, so that the next stages build the page on a known base.

#### Acceptance criteria

1. `src/ui/` SHALL hold an npm project: `package.json`, `package-lock.json`, `index.html`, the Vite configuration, the TypeScript configuration, and `src/` with the entry module and the page.
2. THE project SHALL keep the structure of the official template: its configuration files and its entry module stay, changed only where these requirements need it. THE design SHALL list every file of the template as kept, changed or removed, with the reason.
3. THE demonstration content of the template SHALL be removed: the counter, the logos and images (`src/assets/`, the icons of `public/`), `src/App.css` and the text of the template's `README.md`.
4. `src/ui/CLAUDE.md` SHALL stay byte for byte: its checksum before the build and after it SHALL be equal.
5. THE project SHALL hold no module, folder, service or layer beyond the page, its entry module, the theme file, the CSS entry point and the infrastructure of Requirements 3 and 5: no router, no store, no API or HTTP module, no hooks folder, no placeholder of a later stage.
6. THE project SHALL be private to the repository (`"private": true`) and SHALL NOT enter the Python package; `pyproject.toml` and `uv.lock` SHALL NOT change.
7. THE template's linter SHALL be removed (decision `linter`, answer A): the package `oxlint`, its configuration `_oxlintrc.json` and the `lint` script of `package.json`. No other linter SHALL take its place.

## Requirement 2: Dependencies

**User story:** As the engineer, I want every package pinned and installed from the lockfile, so that every install gives the same versions and the next stages start from a known, compatible set.

#### Acceptance criteria

1. EVERY entry of `dependencies` and `devDependencies` in `package.json` SHALL be an exact version: no `^`, `~`, range, tag, URL or path.
2. `package-lock.json` SHALL be tracked by git and SHALL be the resolution `npm ci` installs. WHEN `npm ci` runs on a tree without `node_modules/`, IT SHALL succeed and SHALL leave `package.json` and `package-lock.json` unchanged.
3. No install SHALL use `--force` or `--legacy-peer-deps`, and no `.npmrc` SHALL set them. AFTER the install, `npm ls --all` in `src/ui/` SHALL exit with 0: no missing, invalid or unmet peer dependency.
4. THE required Node.js and npm versions SHALL be determined in the design from official documentation, and SHALL be written in `README.md`, "Development" (Requirement 10.4).
5. EACH direct dependency SHALL serve a requirement of this stage; THE design SHALL list each one with that requirement. No package of a later stage SHALL be installed: no assistant-ui runtime adapter, `@assistant-ui/react-markdown`, `remark-gfm`, `eventsource-parser`, Vercel AI SDK (`ai`, `@ai-sdk/*`), LLM provider SDK, router, state library or HTTP client.
6. WHEN an official installer (shadcn/ui's or assistant-ui's) adds a package that this stage does not use, THE design SHALL name it and SHALL bring keeping or removing it to the engineer.
7. EVERY command-line tool the build runs from the registry (such as `create-vite` or the shadcn/ui CLI) SHALL run at an exact version named in the design, never `latest`.
8. No dependency SHALL come from Kiro Crew, the Crew App SDK, the Crew Gateway or crew-sdk-chat-lab, and none SHALL point to a path outside `src/ui/`.

## Requirement 3: Styling infrastructure

**User story:** As the engineer, I want Tailwind CSS and the shadcn/ui infrastructure set up as their official guides say, so that assistant-ui's components work in UI stage 3 without new setup.

#### Acceptance criteria

1. Tailwind CSS 4 SHALL be set up through its supported Vite integration, as its official documentation describes for Vite.
2. THE shadcn/ui infrastructure SHALL be set up by shadcn/ui's official installation for Vite: `components.json`, the `cn` helper, the import alias and the CSS variables. ITS style SHALL be one that the chosen assistant-ui version supports; THE design SHALL give the source of that compatibility.
3. No standard UI component SHALL be written by hand, and no shadcn/ui or assistant-ui component SHALL be added in this stage.
4. THE page SHALL be styled with Tailwind utility classes that use the theme's variables (such as `bg-background` and `text-foreground`), and the production CSS SHALL contain the rules of those classes.
5. THE page SHALL use no colour class of Tailwind's own palette (such as `bg-gray-100`): every colour on the page comes from the theme.

## Requirement 4: The IntelliJ Light theme

**User story:** As the engineer, I want the page in the colours of Kiro Crew's IntelliJ Light theme, taken into one CSS file of ours with its source named, so that the look is Crew's while nothing of Crew is needed to build or run the page.

#### Acceptance criteria

1. THE colour values of the page SHALL live in one CSS file of ours, the theme file, under `src/ui/src/`. No other file of ours SHALL hold a colour literal (hex, `rgb()`, `hsl()`, `oklch()` or a colour name).
2. EACH value in the theme file SHALL be a value of the palette, written as the palette writes it.
3. THE theme file SHALL define the CSS variables of the shadcn/ui infrastructure that assistant-ui's components use, each from a palette value. THE design SHALL give the mapping, one row per variable with the palette property it takes. Where the same name means different things, the meaning decides: the palette's `--muted`, a text colour, maps to shadcn/ui's `--muted-foreground`; shadcn/ui's `--muted` is a background. WHEN a variable of shadcn/ui has no fitting palette value (such as its chart or sidebar colours), THE design SHALL name it and SHALL bring the choice to the engineer.
4. THE theme file SHALL take only the palette values the mapping uses: no diff, JSON-highlighting or other colour that no variable takes.
5. A comment at the top of the theme file SHALL name: the source, `https://github.com/kirodotdev/KiroCrew/blob/d8aee993243489b4cbfb5fa4b91151dfbf39d7d3/website/src/styles/theme-palettes.css#L627-L651`; the theme, `intellij-light`; the licence, Apache-2.0; the copyright line of Kiro Crew's `NOTICE`, "Copyright Amazon.com, Inc. or its affiliates."; and that only colour values were taken.
6. THE CSS entry point SHALL stay the stylesheet that `src/main.tsx` imports, and SHALL import the theme file.
7. THE page SHALL have one light theme: no dark values, no `.dark` class, no `prefers-color-scheme` rule, no theme switcher.
8. No font file and no font package SHALL be added; the page uses the system font.
9. Nothing of Kiro Crew SHALL be imported or vendored: no Crew UI component, Crew App SDK, stylesheet, font, asset, Tailwind configuration or other Crew theme. No vendoring script and no `make vendor` target SHALL be added. No file of the project SHALL read the Kiro Crew checkout or any path outside `src/ui/`; Kiro Crew is named only in the comment of 4.5.
10. ON the drawn page, the computed background colour of the page SHALL be the palette's `--bg`, `rgb(239, 240, 242)`, and the colour of the title SHALL be the palette value that the mapping gives `--foreground`.

## Requirement 5: The assistant-ui foundation

**User story:** As the engineer, I want assistant-ui installed and proven to compile with our React, TypeScript and Vite, so that UI stage 3 chooses the chat runtime and adds the chat on a working base.

#### Acceptance criteria

1. `@assistant-ui/react` SHALL be installed at an exact version, through assistant-ui's official installation for a standalone React application. THE design SHALL show that this version supports the chosen React, TypeScript, Vite, Tailwind CSS and shadcn/ui style, from official sources.
2. THE component configuration that assistant-ui's official documentation asks for, such as a registry entry in `components.json`, SHALL be set up.
3. A TypeScript module that imports from `@assistant-ui/react` SHALL pass the project's type check and its production build without error. THE check SHALL put no chat code on the page; IF it leaves a file in the project, THE design SHALL name the file and SHALL bring keeping it to the engineer.
4. THE page SHALL hold no chat runtime, `AssistantRuntimeProvider`, thread, composer, message list, message history, mock conversation, message transport or model integration.
5. No Vercel AI SDK, LLM provider SDK, cloud service or backend framework SHALL be added.

## Requirement 6: The empty page

**User story:** As a visitor, I want the page to open on its title in the IntelliJ Light colours, so that I see the NovaOps RAG application is there before any chat exists.

#### Acceptance criteria

1. THE page SHALL show the heading "NovaOps RAG", and nothing else that is visible: no logo, counter, link, sample conversation, chat control or stage log.
2. THE document title SHALL be "NovaOps RAG".
3. THE page SHALL take its colours from the theme (Requirement 4.10).
4. THE page SHALL make no request outside its own origin. THE sources of the project SHALL call no `fetch`, `XMLHttpRequest`, `WebSocket`, `EventSource` or `navigator.sendBeacon`, and SHALL name no URL of another origin.
5. THE page SHALL render with no Python process, no Weaviate, no Docker and no `.env`.
6. THE browser console SHALL show no error from the page.

## Requirement 7: The development server

**User story:** As the engineer, I want the development server always on the same local address, so that I and the later `/api` proxy find it, and a busy port tells me so instead of moving.

#### Acceptance criteria

1. `make dev` SHALL serve the page on `http://127.0.0.1:5173`, listening on `127.0.0.1` only.
2. WHEN port 5173 on `127.0.0.1` is in use, THE dev server SHALL exit with a non-zero code and a message that names the port, and SHALL NOT take another port.
3. THE address, the port and the rule of 7.2 SHALL be set in one place, named by the design.
4. THE dev server SHALL start without the Python application, Weaviate, Docker or `.env`. IT SHALL have no API proxy and no CORS setting, and the stage SHALL add no HTTP server.

## Requirement 8: The Makefile commands

**User story:** As the engineer, I want three `make` commands for the frontend beside the existing ones, so that I set up, run and build the page from the repository root as I do the RAG.

#### Acceptance criteria

1. `make ui-setup` SHALL install the frontend's packages from `package-lock.json` with `npm ci` in `src/ui/`, and SHALL exit with a non-zero code when the lockfile and `package.json` disagree.
2. `make dev` SHALL start the dev server of Requirement 7.
3. `make build` SHALL type-check the project and then build it for production into `src/ui/dist/`. IT SHALL exit with a non-zero code on a type error or a build error.
4. `make dev` and `make build` SHALL install nothing. WHEN the packages are not installed, THEY SHALL exit with a non-zero code.
5. THE commands SHALL run from the repository root and work on the project in `src/ui/`.
6. THE existing targets and their recipes SHALL stay as they are; `make setup` and `make bootstrap` SHALL install no npm package. THE `.PHONY` line SHALL list the three new targets, and the header comment SHALL list them with one line each.

## Requirement 9: Generated files

**User story:** As the engineer, I want git to see only the sources and the lockfile of the frontend, so that installs, builds and runs leave nothing to commit by mistake.

#### Acceptance criteria

1. AFTER `make ui-setup`, `make build` and a run of `make dev`, `git status` SHALL show no generated file: no `node_modules/`, `dist/`, `*.tsbuildinfo` or Vite cache.
2. THE root `.gitignore` SHALL stay the one owner of the ignore rules, as UI stage 1 made it (its Requirement 6); THE project SHALL hold no `.gitignore` of its own, so the template's `_gitignore` is not kept.
3. `.gitignore` SHALL change only WHEN a file generated in this stage is not yet ignored; THEN one pattern per such file SHALL be added under "# Frontend (src/ui/)", and every existing line SHALL stay.
4. `package.json`, `package-lock.json`, `components.json`, the configuration files, the sources and the theme file SHALL NOT be ignored.

## Requirement 10: Documentation

**User story:** As the engineer, or an agent new to the project, I want the frontend's place, prerequisites and commands written down, so that I can set up and run the page without reading the spec.

#### Acceptance criteria

1. `docs/PROJECT_MAP.md` SHALL show the actual structure of the frontend project in its tree, without `node_modules/` and `dist/`, and `docs/ui-stages/` with both stage documents.
2. ITS table SHALL describe each new place with what it holds and its purpose: the frontend project and its commands, the theme file with the palette's source, `components.json`, and the other places the design adds. THE row of `src/ui/` SHALL no longer say it holds only its rules. THE row of the `Makefile` SHALL name `ui-setup`, `dev` and `build`.
3. THE map SHALL list no place of a later stage.
4. `README.md`, "Development", SHALL document the frontend (decision `docs-place`, answer A): Node.js and npm, with their versions, SHALL join its prerequisites, and `make ui-setup`, `make dev` with its address, and `make build` with its output folder SHALL join its table of commands, one row each. Nothing else in `README.md` SHALL change; its status line "Not decided: … a user interface over `uv run query`" SHALL be reported, not changed. The screenshot and the description of the page stay for UI stage 8.
5. `docs/UI_BRIEF.md`, `docs/HOMEWORK_BRIEF.md` and the stage documents SHALL NOT change; a mismatch the build finds in them SHALL be reported with its line and a proposed wording.

## Requirement 11: The change set

**User story:** As the engineer, I want this stage to add the frontend and change only the files it names, so that the RAG, its commands, its eval and its settings work as before.

#### Acceptance criteria

1. THE change set SHALL be: the new files of the frontend project under `src/ui/`; the `Makefile`, `docs/PROJECT_MAP.md` and `README.md`, changed; `.gitignore`, only under Requirement 9.3; and this spec's own files.
2. No file under `src/rag_advanced/`, `tests/`, `evals/`, `scripts/`, `data/`, `devenv/`, `.agents/`, `.claude/` or `.kiro/steering/` SHALL change; nor `settings.toml`, `pyproject.toml`, `uv.lock`, any `CLAUDE.md`, `docs/UI_BRIEF.md`, `docs/HOMEWORK_BRIEF.md`, `docs/ENGINEERING_CASE_STUDY.md`, the stage documents, the homework specs or the spec of UI stage 1.
3. THE build SHALL call no model, run no command against Weaviate or Docker, read no `.env`, and make no commit or push. IT SHALL install packages only into `src/ui/node_modules/`: no global package and no change to the machine's Node.js or npm. WHEN the machine's Node.js or npm does not meet the required versions, THE build SHALL stop and report it.
4. `uv run pytest` SHALL pass as before the build, with the same count of passed tests.
5. THE files that were untracked before the build (Introduction, "Files outside this stage") SHALL stay as they are, and the check of the change set SHALL list them apart.

## Requirement 12: Acceptance

**User story:** As the engineer, I want each item of the stage's "Done when" checked, so that I can accept the stage and start UI stage 3.

#### Acceptance criteria

1. EACH item of the stage's "Done when" SHALL be met by the requirements and checked as follows. The checks marked "browser" are made by the engineer, as 12.2 says (decision `browser-check`, answer A).

   | Done when | Requirements | Check |
   | --- | --- | --- |
   | 1. The independent npm project exists under `src/ui/` | 1 | the project's files listed; `src/ui/CLAUDE.md` checksum unchanged |
   | 2. Compatible versions documented and pinned | 2.1, 2.4, 2.5, 5.1 | `package.json` quoted: no range; the design's version table; `npm ls --all` exits with 0 |
   | 3. `make ui-setup` installs from `package-lock.json` | 2.2, 2.3, 8.1 | `make ui-setup` on a tree without `node_modules/` exits with 0; `git diff` on `package.json` and `package-lock.json` is empty |
   | 4. `make dev` starts on `127.0.0.1:5173` | 7, 8.2 | the listening address shown by `lsof`; `curl http://127.0.0.1:5173/` returns `index.html` with `<title>NovaOps RAG</title>`; a second `make dev` while the port is in use exits non-zero, naming the port |
   | 5. The browser shows the empty page titled "NovaOps RAG" | 6.1, 6.2, 6.6 | browser: the tab title, the one heading, an empty console |
   | 6. The palette is applied through the local theme file | 4 | the theme file's comment and mapping quoted; a search finds no colour literal outside it; the production CSS holds the palette values; browser: the computed colours of 4.10 |
   | 7. Tailwind CSS and the component infrastructure work | 3 | `components.json` quoted; the production CSS holds the rules of the page's utility classes |
   | 8. assistant-ui passes import and compilation | 5.1 to 5.3 | the check of 5.3 passes `tsc` and `vite build`; the page's sources hold none of 5.4 |
   | 9. TypeScript verification and `make build` succeed | 8.3 | `make build` exits with 0; a type error put in by hand makes it exit non-zero, and is then removed |
   | 10. No Crew installation, checkout, SDK, stylesheet or runtime | 2.8, 4.9 | `package.json` and `package-lock.json` hold no Crew package; a search of the project's files finds no path outside `src/ui/` and names Kiro Crew only in the theme file's comment; no vendoring script, no `make vendor` |
   | 11. No backend, database or LLM provider to start or render | 6.4, 6.5, 7.4 | the dev server starts and the page renders with Weaviate and Docker stopped; the search of 6.4 finds nothing; browser: every request goes to `127.0.0.1:5173` |
   | 12. Python tests pass, no new Python dependency | 11.2, 11.4 | `uv run pytest` before and after, the counts compared; `pyproject.toml` and `uv.lock` unchanged |
   | 13. RAG, CLI, eval and earlier Makefile targets unchanged | 8.6, 11.2 | the `Makefile` diff adds lines only; the change set |
   | 14. Structure, prerequisites and commands documented | 10 | the new rows and lines quoted |
   | 15. Nothing of a later stage | 1.5, 2.5, 3.3, 5.4, 7.4 | the list of direct dependencies; the project's files listed |

2. THE browser checks SHALL be made by the engineer in their own browser (decision `browser-check`, answer A). THE build SHALL first pass every check of 12.1 that needs no browser; THEN it SHALL start `make dev`, and SHALL stop and ask the engineer to open `http://127.0.0.1:5173` and check: the tab title and the one heading, "NovaOps RAG" (6.1, 6.2); the computed background colour of the page, `rgb(239, 240, 242)`, and the colour of the title (4.10); a console with no error (6.6); and every request going to `127.0.0.1:5173` (6.4). THE report SHALL record the engineer's answer for each, and SHALL NOT claim a browser check that the engineer did not report. THE build SHALL use no browser of its own and add no browser tool.
3. THE final report SHALL follow "Required report" of the Implementation Agent Rules, SHALL give the full path of every file written or changed, and SHALL list any problem outside this stage that the build finds, without fixing it.

## Non-functional requirements

1. **Cost.** No model call and no paid service. The npm packages come from the public npm registry at no charge; the size of `src/ui/node_modules/` is reported.
2. **Reproducibility.** Exact versions in `package.json`, the resolution in `package-lock.json`, and exact versions of the command-line tools the build runs.
3. **One owner per concept.** The colour values in the theme file; the address and port of the dev server in one place (Requirement 7.3); the frontend commands in the `Makefile`; the ignore rules in the root `.gitignore`; the frontend's prerequisites in `README.md`, "Development"; the places in `docs/PROJECT_MAP.md`.
4. **Local only.** The dev server listens on `127.0.0.1` only.
5. **Secrets.** The build reads no `.env` and prints no secret; the frontend holds no key.
6. **Style.** The new and changed texts are in English, in the plain style of the existing documents: short sentences, names in backticks.
