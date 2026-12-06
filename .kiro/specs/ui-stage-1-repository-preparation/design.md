# Design: UI stage 1, Repository preparation

## Overview

The stage changes rules and documents only. The build writes one new file, `src/ui/CLAUDE.md`, and edits five: `src/CLAUDE.md`, the "Code rules" bullet of the root `CLAUDE.md`, `.kiro/steering/specs-from-stages.md`, `.gitignore` and `docs/PROJECT_MAP.md`. Every new or changed text is given below in full, so the build copies it and the review reads it here. No code, no dependency, no model call, no database operation, no commit.

The engineer's own edits before the build are part of the change set and are not touched by the build (Requirement 9.1): the scope lines of "Names", "Pipelines" and "Settings" in the root `CLAUDE.md`, the pointer paragraph in `docs/HOMEWORK_BRIEF.md`, the three role names in `docs/UI_BRIEF.md`, and the stage document `docs/ui-stages/ui-stage-1-repository-preparation.md`.

### Who owns which rule after the stage

```mermaid
flowchart LR
    root["CLAUDE.md (root)<br/>repository-wide rules;<br/>Names, Python items marked"]
    src["src/CLAUDE.md<br/>project rules: Python code;<br/>Implementation Agent Rules: all code"]
    ui["src/ui/CLAUDE.md<br/>frontend rules"]
    steer["specs-from-stages.md<br/>UI spec workflow"]
    iar["implementation-rules.md<br/>copy of the Agent Rules, for Kiro"]
    map["docs/PROJECT_MAP.md<br/>the places"]
    ui -- points to --> src
    ui -- points to --> root
    ui -- points to --> steer
    src -. same text, kept by hand .- iar
```

## How the approved requirements are read

The requirements were approved with four places that do not agree with each other. The design does not rewrite them; it reads them as follows.

1. **Requirement 9.2 against 9.1.** 9.2 lists `docs/UI_BRIEF.md` and the stage document among the files that do not change; 9.1 lists them as changed by the engineer before the build. Read: the build does not change them, as 9.2 says of `docs/HOMEWORK_BRIEF.md`. The checks compare them before and after the build (V6).
2. **Scope, out of scope, `docs/UI_BRIEF.md`.** "This stage does not change it" is read as "the build does not change it".
3. **The stage document is untracked.** Against commit `f5f7c04` it is a new file, `?? docs/ui-stages/` in `git status`. Read: it belongs to the engineer's part of 9.1, not to the files untracked before the build of 9.5. The check of the change set lists it with the engineer's files.
4. **Requirement 5.3 against 5.1.9.** 5.1.9 has the steering file bring an open decision "to the engineer"; rule 3 of the file says "an open question for Yuri", and 5.3 keeps the wording of rules 1 to 5. See decision `steering-name`.

## Decisions

### Open: `steering-name`, the name in rule 3 of `specs-from-stages.md`

- **A (recommended):** rule 3 reads "an open question for the engineer". One word beyond what Requirement 5.3 allows; the file then names a role throughout, as rule 5 will ("the engineer has accepted it"), and as the engineer's edits of `docs/UI_BRIEF.md` and the stage document do.
- **B:** rule 3 keeps "Yuri", as 5.3 says. The file then names a person in rule 3 and a role in rule 5.

The texts below are written for A; under B, rule 3 stays as it is today.

### Settled in this design

- **D1. The frontend rules point to the Implementation Agent Rules, they do not import them.** Claude Code loads `src/CLAUDE.md` for every file under `src/` (root `CLAUDE.md`, "Code rules"), so an agent working under `src/ui/` already has the rules. An `@../CLAUDE.md` import would load the file twice and bring the Python project rules in as if they were the frontend's. `tests/CLAUDE.md` and `evals/CLAUDE.md` import it because they are not under `src/`. Assumption: Claude Code loads the `CLAUDE.md` of every folder between the working directory and the file it reads. If the build of a later stage finds that `src/CLAUDE.md` does not reach a file under `src/ui/`, an import line is the fix, and it needs the engineer's word.
- **D2. One scope paragraph in `src/CLAUDE.md`, no other edit there.** Requirement 3.3 keeps "Project rules" and "Implementation Agent Rules" word for word, so the scope goes into the opening paragraph, which is neither.
- **D3. `ui/` comes before `rag_advanced/` in the tree of the project map.** Placed after it, every line of the `rag_advanced/` subtree, about 70, would change its prefix from four spaces to `│   `. Placed before it, the tree gains two lines and changes none.
- **D4. `.gitignore` gains two lines, `node_modules/` and `*.tsbuildinfo`.**
  - `node_modules/`: the npm packages; nothing ignores them today.
  - `*.tsbuildinfo`: the incremental build information of TypeScript, written by `tsc -b`. Vite's React and TypeScript template points it into `node_modules/.tmp/`, but a `tsconfig` without `tsBuildInfoFile` writes it beside itself. It is generated, never a source.
  - Not added, because an existing or new line already covers them or nothing writes them: the build output (`dist/`, ignored today, unanchored); Vite's dependency cache (`node_modules/.vite/`, under `node_modules/`); local env files (`.env.local`, `.env.*.local`, ignored today by `.env.*`); `npm-debug.log*` (npm 7 and later writes its logs to `~/.npm/_logs/`, not into the project); `.eslintcache` and `coverage/` (only with options or a test framework that no stage has chosen yet). A later stage adds a line when it turns one of them on.
  - No tracked file matches either new pattern: `git ls-files --cached --ignored --exclude-standard` lists nothing today.
- **D5. "Pinned" means an exact version in `package.json`, and `package-lock.json` in git.** The stage asks for both "pin dependency versions" and "preserve dependency lockfiles"; the lockfile alone is the second. How stage 2 enforces it (for example `save-exact` in an `.npmrc`) is stage 2's choice.
- **D6. Rule 5 keeps "works" and adds "and is accepted".** Requirement 5.3 allows added words, not removed ones.
- **D7. The new texts name a role.** `src/ui/CLAUDE.md` and the build's edits name no person; where they mean the human owner they say "the engineer".
- **D8. The `.kiro/steering/` and `docs/UI_BRIEF.md` rows of the project map stay as they are.** They already say what Requirement 7.8 asks.

## The texts

### `src/ui/CLAUDE.md` (new; Requirements 1, 2)

```markdown
# Frontend rules

The rules for writing and changing the code under `src/ui/`, the web page
over the query pipeline. Claude Code loads this file when an agent works on a
file under `src/ui/`, together with `src/CLAUDE.md`.

## Rules from elsewhere

- **Implementation Agent Rules.** The rules in `src/CLAUDE.md`, with their
  required report and their verification, hold for the frontend.
- **Repository-wide rules.** The rules of the root `CLAUDE.md` hold here: no
  model calls, secrets, lab code read-only, git, and the names that hold for
  every language.
- **Not here.** The conventions of the Python code do not hold under
  `src/ui/`: the project rules of `src/CLAUDE.md`, and the names that the root
  `CLAUDE.md` marks as the Python code's.

## Frontend rules

- **TypeScript and React.** The code is TypeScript and React, written by
  their conventions.
- **Reuse first.** An established component is reused before a custom one is
  written.
- **Boundaries.** UI components, application state and the communication with
  the backend keep clear boundaries.
- **One owner.** Each concept has one authoritative owner.
- **Nothing speculative.** No abstraction and no dependency that the current
  stage does not need.
- **Supported ways.** A library is used as its official documentation says,
  through its supported integration points.
- **Pinned dependencies.** When a dependency is introduced, its exact version
  is written in `package.json`, and `package-lock.json` is kept in git.
- **The current stage.** The work follows the requirements and the accepted
  decisions of the current UI stage, by `.kiro/steering/specs-from-stages.md`.
- **No later stage.** Nothing that belongs to a later UI stage is introduced.
```

The file names no library, tool, version, folder layout, state library, styling rule or test framework (Requirement 2.6), and no person (D7).

### `src/CLAUDE.md` (Requirement 3)

Only the opening paragraph, lines 3 to 6, changes. Before:

```markdown
The rules for writing and changing the code under `src/` and `tests/`.
Claude Code loads this file when an agent works on a file under `src/`;
`tests/CLAUDE.md` imports it for `tests/`. The names of the project are
in the root `CLAUDE.md`, "Names".
```

After:

```markdown
The rules for writing and changing code. Claude Code loads this file when
an agent works on a file under `src/`, `src/ui/` included;
`tests/CLAUDE.md` and `evals/CLAUDE.md` import it. "Project rules" are the
conventions of the Python code: `src/rag_advanced/`, `tests/` and
`evals/`; the conventions of the frontend, `src/ui/`, are in
`src/ui/CLAUDE.md`. The Implementation Agent Rules hold for every code
change in the repository, the frontend included. The names of the project
are in the root `CLAUDE.md`, "Names".
```

The title, "Project rules" and "Implementation Agent Rules" with "Rules", "Required report" and "Verification" stay word for word. `.kiro/steering/implementation-rules.md`, `tests/CLAUDE.md` and `evals/CLAUDE.md` do not change.

### Root `CLAUDE.md`, "Code rules" (Requirement 4.4)

Before:

```markdown
- **Code rules.** The rules for writing and changing code, the Implementation Agent
  Rules among them, are in `src/CLAUDE.md`. Claude Code loads it when an agent works on
  a file under `src/`, and `tests/CLAUDE.md` imports it for `tests/`.
```

After:

```markdown
- **Code rules.** The rules for writing and changing code are in `src/CLAUDE.md`: its
  project rules for the Python code, its Implementation Agent Rules for all code. The
  rules of the frontend are in `src/ui/CLAUDE.md`. Claude Code loads `src/CLAUDE.md`
  when an agent works on a file under `src/`, and `src/ui/CLAUDE.md` as well under
  `src/ui/`; `tests/CLAUDE.md` imports `src/CLAUDE.md` for `tests/`.
```

Nothing else in the root `CLAUDE.md` changes; the engineer's scope lines stay as they are (Requirement 4.1 to 4.3).

### `.kiro/steering/specs-from-stages.md` (Requirement 5)

Rules 1, 2 and 4 and the opening lines stay. Rule 3, under answer A of `steering-name`:

```markdown
3. **Stay inside the stage.** What the stage does not cover is out of scope. A decision the stage does not make is an open question for the engineer, not a choice the spec makes on its own.
```

Rule 5, before: `A stage starts only when the previous stage works: its "Done when" is met.` After:

```markdown
5. **Stages run in order.** A stage starts only when the previous stage works and is accepted: its "Done when" is met and the engineer has accepted it.
```

Rule 6, new:

```markdown
6. **The homework specs stay.** The specs of the homework's stages 1 to 11, the folders `.kiro/specs/stage-<N>-…/`, keep their folders and their numbering. They were written from `docs/HOMEWORK_BRIEF.md`, not by these rules.
```

Where each rule of Requirement 5.1 stands after the edit:

| 5.1 | Rule of the file |
| --- | --- |
| 1. one stage, one spec | 1 |
| 2. stage documents in `docs/ui-stages/` | 1 |
| 3. named `ui-stage-<N>-<name>.md` | 1 |
| 4. spec in `.kiro/specs/ui-stage-<N>-<name>/` | 1 |
| 5. the brief is context, not requirements | 2 |
| 6. the stage document is the one source | 2 ("take requirements only from the stage") |
| 7. the spec stays inside the stage | 3 |
| 8. acceptance from "Done when" | 4 |
| 9. an open decision goes to the engineer, not decided by Spec Builder or another agent | 3, with the opening line "Read by Spec Builder and by any agent that writes a spec" |
| 10. stages in sequence | 5 |
| 11. a stage starts after the previous one is accepted | 5 |
| 5.2 homework specs keep folders and numbering | 6 |

### `.gitignore` (Requirement 6)

Every existing line stays. Appended at the end, after `store/`:

```gitignore

# Frontend (src/ui/): npm packages and TypeScript build info; its build output goes to dist/, ignored above
node_modules/
*.tsbuildinfo
```

### `docs/PROJECT_MAP.md` (Requirement 7)

Tree, `docs/` (lines 73 to 77): `└── ENGINEERING_CASE_STUDY.md` becomes `├── ENGINEERING_CASE_STUDY.md`, followed by:

```text
│   └── ui-stages/
│       └── ui-stage-1-repository-preparation.md
```

Tree, `src/` (lines 78 to 80), after `│   ├── CLAUDE.md` and before `│   └── rag_advanced/` (D3):

```text
│   ├── ui/
│   │   └── CLAUDE.md
```

Table rows, changed:

| Row | Holds, after | Purpose, after |
| --- | --- | --- |
| `CLAUDE.md` | How an agent works here: names, which hold for every language except those marked as the Python code's; uv, no model calls, secrets, git | unchanged |
| `.gitignore` | What git does not track: the IDE, secrets, the environment, caches, local vector stores, and the frontend's npm packages and TypeScript build info | Keeps `.env`, `.venv` and `node_modules/` out of git |
| `.kiro/specs/` | The specs, one folder per stage, each with `requirements.md`, `design.md` and `tasks.md`: the homework specs, `stage-<N>-…/`, written from `docs/HOMEWORK_BRIEF.md`; and the UI specs, `ui-stage-<N>-<name>/`, each written from its stage document by the rules of `.kiro/steering/specs-from-stages.md` | unchanged |
| `src/CLAUDE.md` | The project rules of the Python code and the Implementation Agent Rules, which hold for all code | Loaded when an agent works on a file under `src/`; imported by `tests/CLAUDE.md` and `evals/CLAUDE.md` |

Table rows, new:

| Row, after the row of | Path | Holds | Purpose |
| --- | --- | --- | --- |
| `docs/UI_BRIEF.md` | `docs/ui-stages/` | One stage document per UI stage, `ui-stage-<N>-<name>.md`, numbered in the order of the roadmap in `docs/UI_BRIEF.md` | The one source of a UI spec's requirements; its "Done when" is the spec's acceptance |
| `src/CLAUDE.md` | `src/ui/` | The frontend workspace: from UI stage 2 an npm project of its own; today only its rules | The web page over the query pipeline, built in the UI stages |
| `src/ui/` | `src/ui/CLAUDE.md` | The rules of the frontend: TypeScript and React, reuse, boundaries, pinned dependencies, the current stage only | Loaded by Claude Code when an agent works on a file under `src/ui/` |

The rows of `.kiro/steering/` and `docs/UI_BRIEF.md` stay (D8). No place of a later stage is added.

## Verification plan

Every check is free: no model call, no Docker, no network. Commands run from the repository root, with literal paths. `<repo>` stands for `/Users/lissdx/dev/ClaudeCode/lesson-07-rag-advanced` in the commands of the tasks.

| Id | When | Command | Expected | Requirements |
| --- | --- | --- | --- | --- |
| V1 | before any edit | `uv run pytest` | passes; the count of passed tests recorded | 9.4 |
| V2 | before any edit | `git diff --stat -- CLAUDE.md docs/HOMEWORK_BRIEF.md docs/UI_BRIEF.md` and `shasum -a 256 docs/ui-stages/ui-stage-1-repository-preparation.md` | recorded: the engineer's edits and the stage document | 9.1, 9.2 |
| V3 | after the edits | `ls -A src/ui` | `CLAUDE.md` alone | 1.1, 1.2 |
| V4 | after | `git diff --exit-code -- src/rag_advanced tests evals scripts data devenv .agents .claude settings.toml pyproject.toml uv.lock Makefile README.md docs/ENGINEERING_CASE_STUDY.md .kiro/steering/implementation-rules.md .kiro/specs` | exit 0, no output; the homework specs and every file of 9.2 unchanged | 3.3, 3.4, 5.4, 9.2 |
| V5 | after | `git diff -- src/CLAUDE.md` | one hunk, the opening paragraph only | 3 |
| V6 | after | V2 again, plus `git diff -- CLAUDE.md` | `docs/HOMEWORK_BRIEF.md`, `docs/UI_BRIEF.md` and the stage document as in V2; `CLAUDE.md` adds only the "Code rules" hunk to the engineer's lines | 4, 8, 9.2 |
| V7 | after | `git check-ignore -v --no-index src/ui/node_modules/react/index.js src/ui/dist/index.html src/ui/tsconfig.app.tsbuildinfo` | each path printed with its pattern: `node_modules/`, `dist/`, `*.tsbuildinfo` | 6.1, 6.2, 6.5 |
| V8 | after | `git check-ignore --no-index src/ui/CLAUDE.md src/ui/package.json src/ui/package-lock.json src/ui/index.html src/ui/vite.config.ts src/ui/tsconfig.json src/ui/src/App.tsx .env.example` | no output, exit 1: none ignored | 6.3, 6.5 |
| V9 | after | `git diff -- .gitignore` | additions only | 6.4 |
| V10 | after | `grep -n -E 'Python|src/ui' src/CLAUDE.md`, `grep -n 'Code rules' CLAUDE.md`, `grep -n -E '^[0-9]\.' .kiro/steering/specs-from-stages.md` | the scope lines and the six rules, quoted in the report | 2, 3, 4.4, 5 |
| V11 | after | `grep -c 'Yuri' src/ui/CLAUDE.md` and the same on `.kiro/steering/specs-from-stages.md` | `0` for both (under answer B of `steering-name`, `1` for the steering file) | D7 |
| V12 | after | `git diff -- docs/PROJECT_MAP.md` | the tree lines and the rows of this design, nothing else | 7 |
| V13 | after | `uv run pytest` | passes with the count of V1 | 9.4 |
| V14 | last | `git status --porcelain` | modified: `.gitignore`, `.kiro/steering/specs-from-stages.md`, `CLAUDE.md`, `docs/HOMEWORK_BRIEF.md`, `docs/PROJECT_MAP.md`, `docs/UI_BRIEF.md`, `src/CLAUDE.md`; untracked, the engineer's and this stage's: `docs/ui-stages/`, `src/ui/`, `.kiro/specs/ui-stage-1-repository-preparation/`; untracked before the build, listed apart: the eight `STOP` files and `.kiro/specs/store-in-each-chunk-the/` | 9.1, 9.5, 10 |

Each "Done when" item of the stage maps to these checks through the table of Requirement 10.

### When a check fails

- V1 fails before any edit: the build stops and reports the failure; the stage changes no Python code, so the failure is outside it.
- V4, V6, V9 or V12 shows a change outside this design: the build undoes its own change of that file and reports; it never touches the engineer's edits.
- V7 or V8 gives another result: the build reports the pattern and the path, and changes `.gitignore` only within D4.
- Any other failure is reported with the command and its output, without a workaround.

## Requirements traceability

| Requirement | Where in this design |
| --- | --- |
| 1. The frontend workspace | `src/ui/CLAUDE.md`; V3 |
| 2. The rules of the frontend | `src/ui/CLAUDE.md`; D1, D5, D7; V10, V11 |
| 3. The scope of the Python rules | `src/CLAUDE.md`; D2; V4, V5 |
| 4. The scope of the root rules | Root `CLAUDE.md`, "Code rules"; V6, V10 |
| 5. The workflow of the UI specs | `specs-from-stages.md`; decision `steering-name`; D6; V4, V10, V11 |
| 6. Repository hygiene | `.gitignore`; D4; V7, V8, V9 |
| 7. The project map | `docs/PROJECT_MAP.md`; D3, D8; V12 |
| 8. The pointer from the homework brief | not built; V2, V6 |
| 9. The change set | "How the approved requirements are read"; V2, V4, V6, V13, V14 |
| 10. Acceptance | Verification plan; the report follows "Required report" of the Implementation Agent Rules |

## Cost

None: no model call, no paid service, no install. The ordinary tests of V1 and V13 call no model and need no Docker.
