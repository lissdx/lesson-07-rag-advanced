# Requirements: UI stage 1, Repository preparation

## Introduction

[`docs/ui-stages/ui-stage-1-repository-preparation.md`](../../../docs/ui-stages/ui-stage-1-repository-preparation.md), "Objective": "Prepare the existing repository for the development of the standalone NovaOps RAG web application. Establish the directory structure, development rules, specification workflow and documentation boundaries before introducing frontend or HTTP server implementation. Preserve the existing RAG pipeline, CLI commands, evaluation framework and their engineering conventions."

The stage document is the one source of these requirements ([`.kiro/steering/specs-from-stages.md`](../../steering/specs-from-stages.md), rule 2). [`docs/UI_BRIEF.md`](../../../docs/UI_BRIEF.md), section 5, item 1, is background: "The places and the rules, no code: `src/ui/` with its `CLAUDE.md`; the line in `src/CLAUDE.md`; the page's entries in `.gitignore` and `docs/PROJECT_MAP.md`; a pointer from `HOMEWORK_BRIEF.md` to this brief."

### What the repository holds today

Read on 2026-12-06, at commit `f5f7c04`:

- **The spec workflow already exists.** Commit `f5f7c04` added [`.kiro/steering/specs-from-stages.md`](../../steering/specs-from-stages.md), "as in crew-sdk-chat-lab", with five rules. They cover ten of the eleven rules that the stage's Requirement 4 lists. The eleventh differs: the stage says a stage starts only after the previous one is *accepted*, rule 5 says "works: its 'Done when' is met". The stage's line "Preserve the existing homework specifications and their numbering" has no rule.
- **The Implementation Agent Rules have two copies.** `src/CLAUDE.md`, section "Implementation Agent Rules", and [`.kiro/steering/implementation-rules.md`](../../steering/implementation-rules.md) hold the same text; `docs/PROJECT_MAP.md` says a change to a rule is made in both. The rules name no language.
- **Python-specific rules, in `src/CLAUDE.md`.** Its first line covers "the code under `src/` and `tests/`", which takes in `src/ui/` too. Its "Project rules", "Settings first" and "Factories", are about the Python settings module. Claude Code loads `src/CLAUDE.md` for every file under `src/`, so an agent working under `src/ui/` gets it beside `src/ui/CLAUDE.md`. `tests/CLAUDE.md` and `evals/CLAUDE.md` import it.
- **Python-specific rules, in the root `CLAUDE.md`.** The engineer marked them on 2026-12-06, uncommitted: "Names" holds for every language except where an item says the Python code, and "Suffixes", the test name form, the snake_case module rule with `tests/` without `__init__.py`, "Pipelines" and "Settings" say the Python code. "Python through uv" names Python in its title. Its "Code rules" bullet still sends every file under `src/` to `src/CLAUDE.md`. See decision `root-names`.
- **`.gitignore`** has `build/` and `dist/` under "# Python". Both are unanchored, so they already ignore `src/ui/dist/`. `.env.*` already ignores a `src/ui/.env.local`. Nothing ignores `node_modules/`.
- **`docs/PROJECT_MAP.md`** already lists `.kiro/steering/` and `docs/UI_BRIEF.md`. It does not list `docs/ui-stages/`, `src/ui/` or the folder name of a UI spec.
- **`docs/HOMEWORK_BRIEF.md`**: the engineer added the pointer to `docs/UI_BRIEF.md` on 2026-12-06, after "Read with it"; uncommitted. `docs/UI_BRIEF.md` links back to it.
- **The Python package** is built by `uv_build` from `src/rag_advanced/` alone, so a folder `src/ui/` does not enter it.
- **Files outside this stage.** The working tree already holds untracked files: a `STOP` file in eight homework spec folders (`stage-1`, `stage-4`, `stage-6` to `stage-11`), `.kiro/specs/store-in-each-chunk-the/`, and `docs/ui-stages/` with the stage document.
- **crew-sdk-chat-lab was not read**, by the engineer's decision `lab-reading` (B). `.kiro/steering/specs-from-stages.md` from commit `f5f7c04` is the lab's workflow, adapted, and the base of Requirement 5.

### Conflicts and decisions

The stage asks to report conflicting instructions before changing their scope.

1. **`root-names`: the Python rules of the root `CLAUDE.md`.** Done when item 2 needs every Python-specific convention to have a clear scope, but the stage names only `src/CLAUDE.md` for the Python rules. Options:
   - **A (recommended):** two scope lines in the root `CLAUDE.md` (Requirement 4): "Names" marks which of its items hold for the Python code only, and "Code rules" names `src/ui/CLAUDE.md`. Each rule then carries its own scope, and no other file overrides it.
   - **B:** the root `CLAUDE.md` stays as it is; `src/ui/CLAUDE.md` lists which root rules do not hold for the frontend. The frontend file then overrides another file's rules, and the root file still reads as if its names held everywhere.

   **Answered A by the engineer**, who made criteria 4.1 to 4.3.
2. **`brief-pointer`: who adds the pointer to `docs/HOMEWORK_BRIEF.md`.** The stage asks for it (Requirement 6 of the stage, Done when item 9). In the homework stages, the engineer edited `docs/HOMEWORK_BRIEF.md` and the spec agents did not. Options:
   - **A (recommended):** the build adds the one sentence of Requirement 8, as the stage asks; nothing else in the brief changes.
   - **B:** the engineer adds it; the spec gives the sentence and the acceptance checks that it is there.

   **Answered B**; the engineer added the pointer.
3. **`lab-reading`: crew-sdk-chat-lab.** The stage asks to review the lab's spec workflow. The lab is outside this session's working directories, and the global rules forbid reading around that block. Options:
   - **A (recommended):** the engineer adds the lab's folder to the session with `/add-dir` before the design; the design compares the lab's workflow with `.kiro/steering/specs-from-stages.md` and reports differences. Reading only, nothing of the lab is copied without the engineer's word.
   - **B:** no reading; the design takes `.kiro/steering/specs-from-stages.md`, which commit `f5f7c04` wrote from the lab, as the adaptation.

   **Answered B.**

The requirements below follow the engineer's answers.

### Scope

In scope:

- the folder `src/ui/` with its `CLAUDE.md`;
- the scope line of `src/CLAUDE.md`, and the "Code rules" bullet of the root `CLAUDE.md`; its "Names", "Pipelines" and "Settings" were scoped by the engineer (decision `root-names`);
- `.kiro/steering/specs-from-stages.md`, brought to the eleven rules of the stage and the rule on the homework specs;
- `.gitignore`, for the files that npm, Vite and TypeScript generate;
- `docs/PROJECT_MAP.md`; and the engineer's paragraph in `docs/HOMEWORK_BRIEF.md`, checked and quoted (decision `brief-pointer`);
- the checks that the change set holds nothing else.

Out of scope:

- everything in the stage's "Out of Scope": the npm project, React, TypeScript, Vite and Tailwind CSS configuration, the IntelliJ light theme, assistant-ui, the chat, the stage log, the FastAPI server, the HTTP and SSE contracts, the RAG pipeline, the database, the eval, any refactoring of Python code, deployment;
- the folders of later stages: `src/rag_advanced/server/`, and any file under `src/ui/` other than its `CLAUDE.md`;
- the text of the Implementation Agent Rules, in either copy;
- `.kiro/steering/implementation-rules.md`;
- the homework specs, `.kiro/specs/stage-*/`, and the untracked `.kiro/specs/store-in-each-chunk-the/` and `STOP` files;
- `docs/UI_BRIEF.md`, including its section 9, "Current Status", which says no UI stage has started; the brief is background, and this stage does not change it;
- `README.md`, `docs/ENGINEERING_CASE_STUDY.md`, `settings.toml`, `pyproject.toml`, `uv.lock`, the `Makefile`;
- any commit or push; any model call; any database operation; any install.

## Glossary

- **Stage document**: one file `docs/ui-stages/ui-stage-<N>-<name>.md`, the requirements of one UI stage.
- **UI spec**: the spec written from one stage document, in `.kiro/specs/ui-stage-<N>-<name>/`.
- **Homework specs**: the specs of the homework's stages 1 to 11, in the folders `.kiro/specs/stage-<N>-…/`, written from `docs/HOMEWORK_BRIEF.md`.
- **Frontend workspace**: `src/ui/`, from UI stage 2 an npm project of its own.
- **Python code**: the code under `src/rag_advanced/`, `tests/` and `evals/`.
- **Repository-wide rules**: the rules of the root `CLAUDE.md` that hold for every change, whatever its language: no model calls, secrets, lab code read-only, git.
- **Change set**: every file this stage adds, changes or deletes, by the build or by the engineer, against commit `f5f7c04`.

## Requirement 1: The frontend workspace

**User story:** As the engineer, I want a folder of its own for the web page, so that UI stage 2 starts its npm project there without touching the Python package.

#### Acceptance criteria

1. THE folder `src/ui/` SHALL exist and SHALL hold one file, `src/ui/CLAUDE.md`.
2. `src/ui/` SHALL hold no `package.json`, `package-lock.json`, `node_modules/`, configuration of Vite, TypeScript or Tailwind CSS, `index.html`, source module, or placeholder for a later stage.
3. THE build SHALL run no `npm`, `npx` or other package manager.

## Requirement 2: The rules of the frontend

**User story:** As the engineer, I want the rules of frontend work in one file beside the frontend, so that an agent writing TypeScript and React follows rules meant for it, and not the conventions of the Python code.

#### Acceptance criteria

1. `src/ui/CLAUDE.md` SHALL say that it holds the rules for writing and changing the code under `src/ui/`, and that Claude Code loads it when an agent works on a file there.
2. IT SHALL state these rules of the stage, each once:
   1. the code is TypeScript and React, written by their conventions;
   2. an established component is reused before a custom one is written;
   3. UI components, application state and the communication with the backend keep clear boundaries;
   4. each concept has one authoritative owner;
   5. no speculative abstraction and no dependency that a stage does not need;
   6. the official documentation and the supported integration points of a library are followed;
   7. when a dependency is introduced, its version is pinned and its lockfile, `package-lock.json`, is kept in git;
   8. the work follows the requirements and the accepted decisions of the current UI stage, by `.kiro/steering/specs-from-stages.md`;
   9. no functionality of a later stage is introduced.
3. IT SHALL say that the Implementation Agent Rules, with their required report and verification, hold for the frontend, and SHALL point to their text in `src/CLAUDE.md`. IT SHALL NOT copy that text: the rules already have two copies, kept equal by hand.
4. IT SHALL say that the repository-wide rules of the root `CLAUDE.md` hold for the frontend, and SHALL point to them without restating them.
5. IT SHALL say that the conventions of the Python code, in `src/CLAUDE.md` and those marked as Python's in the root `CLAUDE.md`, do not hold under `src/ui/`.
6. IT SHALL set no detailed frontend architecture: no folder layout inside `src/ui/`, no state library, no styling rules, no test framework, and no library, tool or version that a later stage chooses.

## Requirement 3: The scope of the Python rules

**User story:** As the engineer, I want `src/CLAUDE.md` to say that its conventions are those of the Python code, so that an agent working under `src/ui/`, which Claude Code gives `src/CLAUDE.md` as well, does not apply them to TypeScript.

#### Acceptance criteria

1. `src/CLAUDE.md` SHALL say that its "Project rules" are the conventions of the Python code (`src/rag_advanced/`, `tests/`, `evals/`), and that the conventions of the frontend are in `src/ui/CLAUDE.md`.
2. IT SHALL say that its Implementation Agent Rules hold for every code change in the repository, the frontend included.
3. THE text of "Project rules" and of "Implementation Agent Rules", with "Rules", "Required report" and "Verification", SHALL stay word for word. `.kiro/steering/implementation-rules.md` SHALL NOT change, so the two copies keep the same text.
4. `tests/CLAUDE.md` and `evals/CLAUDE.md` SHALL NOT change; they keep importing `src/CLAUDE.md`.

## Requirement 4: The scope of the root rules (decision `root-names`, answer A)

**User story:** As the engineer, I want the root `CLAUDE.md` to mark which of its rules are the Python code's, so that every rule carries its own scope and the frontend's rules need not override another file.

#### Acceptance criteria

1. "Names" of the root `CLAUDE.md` SHALL say which of its items hold for the Python code only: "Suffixes"; the form of a test name, `test_<unit>_<what it does>[_<condition or outcome>]`; a module of its own per public implementation, "named after it in snake_case"; and "`tests/` has no `__init__.py`, so every test file name is unique in the project". Met by the engineer's edit; the build checks it and does not change it.
2. "Names" SHALL say that its other items hold for every language: "Role", "Library names", "Verbs", the names of test doubles, and "A folder is a short noun for its area". Met by the engineer's edit; the build checks it and does not change it.
3. "Pipelines", "Python through uv" and "Settings" SHALL say that they concern the Python code. Met by the engineer's edit; the build checks it and does not change it.
4. THE "Code rules" bullet SHALL say that the rules of the Python code are in `src/CLAUDE.md` and those of the frontend in `src/ui/CLAUDE.md`, and that the Implementation Agent Rules in `src/CLAUDE.md` hold for all code.
5. No rule of the root `CLAUDE.md` SHALL change its meaning; only its scope is stated. Its imports of `README.md` and `docs/PROJECT_MAP.md` SHALL stay.

## Requirement 5: The workflow of the UI specs

**User story:** As the engineer, I want the rules for writing a UI spec in `.kiro/steering/`, so that Spec Builder and every agent write one spec per stage, inside the stage, and bring open decisions to me.

#### Acceptance criteria

1. `.kiro/steering/specs-from-stages.md` SHALL state each rule of the stage's Requirement 4:
   1. one UI stage produces one spec;
   2. the stage documents live in `docs/ui-stages/`;
   3. a stage document is named `ui-stage-<N>-<name>.md`;
   4. a UI spec lives in `.kiro/specs/ui-stage-<N>-<name>/`;
   5. `docs/UI_BRIEF.md` gives product and architectural context, not stage requirements;
   6. the current stage document is the one source of its requirements;
   7. the spec stays inside the scope of its stage;
   8. the acceptance criteria come from the stage document, its "Done when";
   9. a decision the stage does not make is brought to the engineer, not made by Spec Builder or another agent on its own;
   10. the stages are built in sequence;
   11. a stage starts only after the previous stage is accepted: its "Done when" is met and the engineer has accepted it.
2. IT SHALL say that the homework specs keep their folders and their numbering, and that they are written from `docs/HOMEWORK_BRIEF.md`, not by this file's rules.
3. ITS five rules of commit `f5f7c04` SHALL keep their wording, apart from the words that criteria 1.11 and 2 add.
4. No homework spec file SHALL change.

## Requirement 6: Repository hygiene

**User story:** As the engineer, I want git to ignore what npm, Vite and TypeScript generate, so that UI stage 2 can install and build without generated files reaching git, while the sources, the configuration and `package-lock.json` are tracked.

#### Acceptance criteria

1. `.gitignore` SHALL ignore the generated dependencies (`node_modules/`), the build output and the local caches and logs of frontend development.
2. FOR the build output, it SHALL reuse the existing unanchored `dist/`; a line SHALL NOT be added for what an existing line already ignores.
3. IT SHALL NOT ignore frontend source code, configuration files, `package.json`, `package-lock.json` or `src/ui/CLAUDE.md`.
4. EVERY existing line SHALL stay, the Python and secrets lines included.
5. `git check-ignore` SHALL report as ignored `src/ui/node_modules/react/index.js`, `src/ui/dist/index.html` and one example path of every pattern the build adds; and SHALL report as not ignored `src/ui/CLAUDE.md`, `src/ui/package.json`, `src/ui/package-lock.json`, `src/ui/index.html`, `src/ui/vite.config.ts`, `src/ui/tsconfig.json` and `src/ui/src/App.tsx`. The paths need not exist.

## Requirement 7: The project map

**User story:** As the engineer, or an agent new to the project, I want `docs/PROJECT_MAP.md` to show the frontend workspace, the UI stages and the UI specs, so that the map stays the one description of the repository.

#### Acceptance criteria

1. THE tree SHALL show `src/ui/` with `CLAUDE.md`, and `docs/ui-stages/` with `ui-stage-1-repository-preparation.md`.
2. THE table SHALL have a row for `src/ui/`: the frontend workspace, an npm project of its own from UI stage 2, today holding only its rules.
3. THE table SHALL have a row for `src/ui/CLAUDE.md`: the rules of the frontend, loaded by Claude Code when an agent works on a file under `src/ui/`.
4. THE table SHALL have a row for `docs/ui-stages/`: one stage document per UI stage, named `ui-stage-<N>-<name>.md`, the one source of a UI spec's requirements.
5. THE row of `.kiro/specs/` SHALL say that it holds the homework specs, `stage-<N>-…/`, and the UI specs, `ui-stage-<N>-<name>/`, each UI spec written from its stage document by the rules of `.kiro/steering/specs-from-stages.md`.
6. THE row of `src/CLAUDE.md` SHALL say that its project rules are those of the Python code and its Implementation Agent Rules hold for all code. THE row of `CLAUDE.md` SHALL say that its names hold for every language except those marked as the Python code's.
7. THE row of `.gitignore` SHALL say that it also keeps the frontend's generated files out of git.
8. THE rows of `docs/UI_BRIEF.md` and `.kiro/steering/` SHALL keep saying that the brief is background and that the steering holds the workflow of the UI specs.
9. No place of a later stage, such as `src/rag_advanced/server/` or `src/ui/package.json`, SHALL be listed; the map lists a place only when it exists or is decided.

## Requirement 8: The pointer from the homework brief (decision `brief-pointer`, answer B)

**User story:** As a reader of `docs/HOMEWORK_BRIEF.md`, I want a pointer to the UI brief, so that I find the brief of the web page from the brief of the RAG.

#### Acceptance criteria

1. THE paragraph after "Read with it" in `docs/HOMEWORK_BRIEF.md` SHALL point to `UI_BRIEF.md`. The engineer's text: "The work goes on after the homework with a web page over the query pipeline. The page is not part of the homework; it is built in UI stages and described in [`UI_BRIEF.md`](UI_BRIEF.md)."
2. Nothing else in `docs/HOMEWORK_BRIEF.md` SHALL change: its goal, its decisions and its stages 1 to 11 stay as they are.
3. The engineer added the paragraph; the build does not change the brief, and the acceptance checks that the paragraph is there and that the diff of the brief shows it alone.

## Requirement 9: The change set

**User story:** As the engineer, I want this stage to change only the rules and documents it names, so that the RAG, its commands, its eval and its settings work as before.

#### Acceptance criteria

1. THE change set SHALL be: `src/ui/CLAUDE.md`, new; `src/CLAUDE.md`, `.kiro/steering/specs-from-stages.md`, `.gitignore` and `docs/PROJECT_MAP.md`, changed by the build; `CLAUDE.md`, changed: "Names", "Pipelines" and "Settings" by the engineer before the build, "Code rules" by the build; `docs/HOMEWORK_BRIEF.md`, `docs/UI_BRIEF.md` and the stage document, changed by the engineer before the build; and this spec's own files.
2. No file under `src/rag_advanced/`, `tests/`, `evals/`, `scripts/`, `data/`, `devenv/`, `.agents/` or `.claude/` SHALL change; nor `settings.toml`, `pyproject.toml`, `uv.lock`, the `Makefile`, `README.md`, `docs/UI_BRIEF.md`, `docs/ENGINEERING_CASE_STUDY.md`, `.kiro/steering/implementation-rules.md`, the stage document, or any homework spec file. THE build SHALL NOT change `docs/HOMEWORK_BRIEF.md`, which the engineer changed before it.
3. THE build SHALL install nothing, call no model, run no command against Weaviate or Docker, and make no commit or push.
4. `uv run pytest` SHALL pass as it did before the change; it calls no model and needs no Docker.
5. THE files that were untracked before the build (Introduction, "Files outside this stage") SHALL stay as they are, and the check of the change set SHALL list them apart.

## Requirement 10: Acceptance

**User story:** As the engineer, I want each item of the stage's "Done when" checked, so that I can accept the stage and start UI stage 2.

#### Acceptance criteria

1. EACH item of the stage's "Done when" SHALL be met by the requirements and checked as follows:

   | Done when | Requirements | Check |
   | --- | --- | --- |
   | 1. `src/ui/` exists with its own `CLAUDE.md` | 1.1, 2 | the folder and its one file are listed |
   | 2. Python and frontend conventions have clear scopes | 2.5, 3.1, 4 | the scope lines are quoted |
   | 3. The Implementation Agent Rules and repository-wide rules are kept | 2.3, 2.4, 3.2, 3.3 | the two copies of the rules compared; the diff of the root `CLAUDE.md` shows scope lines only |
   | 4. The UI spec workflow is in `.kiro/steering/` | 5.1, 5.3 | each rule of 5.1 quoted from the file |
   | 5. Stage documents and specs have their places and names | 5.1.2 to 5.1.4, 7.4, 7.5 | quoted |
   | 6. The homework specs are unchanged | 5.2, 5.4, 9.2 | `git diff` on `.kiro/specs/stage-*` is empty |
   | 7. `.gitignore` covers the generated frontend files, not the sources or lockfiles | 6 | the `git check-ignore` results of 6.5 |
   | 8. `docs/PROJECT_MAP.md` shows the new structure | 7 | the new rows quoted |
   | 9. `docs/HOMEWORK_BRIEF.md` references `docs/UI_BRIEF.md` | 8 | the engineer's paragraph checked and quoted; the diff of the brief shows it alone |
   | 10. No application code and no dependencies | 1.2, 1.3, 9.2, 9.3 | the change set; `pyproject.toml` and `uv.lock` unchanged |
   | 11. No RAG, CLI, eval or configuration change | 9.2, 9.4 | the change set; `uv run pytest` |
   | 12. Only the authorized changes | 9.1, 9.5 | `git status` lists the files of 9.1, and the untracked files of 9.5 apart |

2. THE final report SHALL follow "Required report" of the Implementation Agent Rules, and SHALL list any problem outside this stage that the build finds, without fixing it.

## Non-functional requirements

1. **Cost.** None: no model call, no paid service, no install.
2. **One owner per rule.** Each rule has one text: the repository-wide rules in the root `CLAUDE.md`, the Python conventions in `src/CLAUDE.md` (and in the root `CLAUDE.md`, marked as Python's), the frontend's in `src/ui/CLAUDE.md`, the spec workflow in `.kiro/steering/specs-from-stages.md`, the places in `docs/PROJECT_MAP.md`. The Implementation Agent Rules keep their two copies, and no third is made.
3. **Style.** The new and changed texts are in English, in the plain style of the existing rules: short sentences, one rule per bullet, names in backticks.
4. **Secrets.** The build reads no `.env` and prints no secret.
