# Tasks: UI stage 1, Repository preparation

Built from [`requirements.md`](requirements.md) and [`design.md`](design.md), both approved on 2026-12-06.

**Rulings that hold for every task.**

- Decision `steering-name` was answered A: rule 3 of `.kiro/steering/specs-from-stages.md` says "the engineer". The design was approved with its heading "Open: `steering-name`", its sentence on answer B and the bracket on answer B in V11 left in place; read them as answered A. Requirement 5.3 is read with "Yuri" in rule 3 becoming "the engineer".
- The places where the approved requirements disagree are read as "How the approved requirements are read" in the design says: the build does not change `docs/HOMEWORK_BRIEF.md`, `docs/UI_BRIEF.md` or the stage document, and the stage document counts as the engineer's file.

**How the build works.**

- The engineer's edits made before the build are never touched: the "Names", "Pipelines" and "Settings" lines of the root `CLAUDE.md`, `docs/HOMEWORK_BRIEF.md`, `docs/UI_BRIEF.md` and `docs/ui-stages/ui-stage-1-repository-preparation.md`.
- Files are created and changed with the editor tools (Write, Edit), with the texts of the design, copied as they are.
- Shell commands use literal absolute paths, no `cd`, no shell variables and no globs, one purpose per call. In the commands below, the repository is `/Users/lissdx/dev/ClaudeCode/lesson-07-rag-advanced`.
- No install, no model call, no Docker or Weaviate command, no commit or push.
- A check that fails stops the task; the build reports the command and its output and goes on only on the engineer's word (design, "When a check fails").

## Tasks

- [x] 1. Record the state before the build
  - [x] 1.1 Run `uv --directory /Users/lissdx/dev/ClaudeCode/lesson-07-rag-advanced run pytest` and record, as a note under this task, the numbers of passed, skipped and deselected tests. When it fails, stop: the stage changes no Python code, so the failure is outside it, and the build reports it (V1).
    _Requirements: 9.4_
    Note, 2026-12-06: `709 passed, 32 deselected in 2.59s`; none skipped.
  - [x] 1.2 Record, as a note under this task, the output of `git -C /Users/lissdx/dev/ClaudeCode/lesson-07-rag-advanced diff --stat -- CLAUDE.md docs/HOMEWORK_BRIEF.md docs/UI_BRIEF.md` and of `shasum -a 256 /Users/lissdx/dev/ClaudeCode/lesson-07-rag-advanced/docs/ui-stages/ui-stage-1-repository-preparation.md` (V2).
    _Requirements: 9.1, 9.2_
    Note, 2026-12-06: `CLAUDE.md | 20 ++++++++++----------`, `docs/HOMEWORK_BRIEF.md | 2 ++`, `docs/UI_BRIEF.md | 6 +++---`, `3 files changed, 15 insertions(+), 13 deletions(-)`; the stage document: `761c0df1d31fc79c122f29da7c93e783ea776b63238351d5e28ddf9b95c7a4ef`.
  - [x] 1.3 Record, as a note under this task, the output of `git -C /Users/lissdx/dev/ClaudeCode/lesson-07-rag-advanced status --porcelain`. Expected: `M CLAUDE.md`, `M docs/HOMEWORK_BRIEF.md`, `M docs/UI_BRIEF.md`; untracked: the eight `STOP` files, `.kiro/specs/store-in-each-chunk-the/`, `.kiro/specs/ui-stage-1-repository-preparation/` and `docs/ui-stages/`. Any other entry is reported before the next task.
    _Requirements: 9.1, 9.5_
    Note, 2026-12-06: exactly the expected entries: ` M CLAUDE.md`, ` M docs/HOMEWORK_BRIEF.md`, ` M docs/UI_BRIEF.md`; `??` the `STOP` files of `stage-1`, `stage-10`, `stage-11`, `stage-4`, `stage-6`, `stage-7`, `stage-8`, `stage-9`, `.kiro/specs/store-in-each-chunk-the/`, `.kiro/specs/ui-stage-1-repository-preparation/`, `docs/ui-stages/`. No other entry.

- [x] 2. Create the frontend workspace with its rules
  - [x] 2.1 Create `src/ui/CLAUDE.md` with the text of the design, "`src/ui/CLAUDE.md` (new)", copied as it is. Create no other file or folder under `src/ui/`.
    _Requirements: 1.1, 1.2, 2.1 to 2.6_
  - [x] 2.2 Check: `ls -A /Users/lissdx/dev/ClaudeCode/lesson-07-rag-advanced/src/ui` prints `CLAUDE.md` alone (V3); `grep -c 'Yuri' /Users/lissdx/dev/ClaudeCode/lesson-07-rag-advanced/src/ui/CLAUDE.md` prints `0` (V11).
    _Requirements: 1.1, 1.2, 1.3_

- [x] 3. Scope the rules of `src/CLAUDE.md`
  - [x] 3.1 Replace the opening paragraph of `src/CLAUDE.md`, lines 3 to 6, with the "After" text of the design, "`src/CLAUDE.md`". Change nothing else in the file.
    _Requirements: 3.1, 3.2, 3.3_
  - [x] 3.2 Check: `git -C /Users/lissdx/dev/ClaudeCode/lesson-07-rag-advanced diff -- src/CLAUDE.md` shows one hunk, the opening paragraph only, and no line of "Project rules" or "Implementation Agent Rules" (V5).
    _Requirements: 3.3_

- [x] 4. Point the root `CLAUDE.md` to both rule files
  - [x] 4.1 Replace the "Code rules" bullet of the root `CLAUDE.md` with the "After" text of the design, "Root `CLAUDE.md`, 'Code rules'". Change no other line; the engineer's lines of "Names", "Pipelines" and "Settings" stay as they are.
    _Requirements: 4.4, 4.5_
  - [x] 4.2 Check: `git -C /Users/lissdx/dev/ClaudeCode/lesson-07-rag-advanced diff -- CLAUDE.md` shows the engineer's lines of task 1.2 and, besides them, only the lines of the "Code rules" bullet; the imports of `README.md` and `docs/PROJECT_MAP.md` stay (V6).
    _Requirements: 4.1 to 4.5_

- [x] 5. Bring the spec workflow to the rules of the stage
  - [x] 5.1 In `.kiro/steering/specs-from-stages.md`, replace rules 3 and 5 with the texts of the design, "`.kiro/steering/specs-from-stages.md`", and add rule 6 after rule 5. Rules 1, 2 and 4 and the opening lines stay as they are.
    _Requirements: 5.1, 5.2, 5.3_
  - [x] 5.2 Check: `grep -n -E '^[0-9]\.' /Users/lissdx/dev/ClaudeCode/lesson-07-rag-advanced/.kiro/steering/specs-from-stages.md` prints six rules; `grep -c 'Yuri' /Users/lissdx/dev/ClaudeCode/lesson-07-rag-advanced/.kiro/steering/specs-from-stages.md` prints `0` (V10, V11). Quote each rule in the report against the table "Where each rule of Requirement 5.1 stands" of the design.
    _Requirements: 5.1, 5.2_

- [x] 6. Ignore the generated files of the frontend
  - [x] 6.1 Append to `.gitignore`, after `store/`, the blank line, the comment and the two lines of the design, "`.gitignore`". Change no existing line.
    _Requirements: 6.1, 6.2, 6.4_
  - [x] 6.2 Check: `git -C /Users/lissdx/dev/ClaudeCode/lesson-07-rag-advanced diff -- .gitignore` shows additions only (V9).
    _Requirements: 6.4_
  - [x] 6.3 Check: `git -C /Users/lissdx/dev/ClaudeCode/lesson-07-rag-advanced check-ignore -v --no-index src/ui/node_modules/react/index.js src/ui/dist/index.html src/ui/tsconfig.app.tsbuildinfo` prints each path with its pattern, `node_modules/`, `dist/` and `*.tsbuildinfo` (V7).
    _Requirements: 6.1, 6.2, 6.5_
  - [x] 6.4 Check: `git -C /Users/lissdx/dev/ClaudeCode/lesson-07-rag-advanced check-ignore --no-index src/ui/CLAUDE.md src/ui/package.json src/ui/package-lock.json src/ui/index.html src/ui/vite.config.ts src/ui/tsconfig.json src/ui/src/App.tsx .env.example` prints nothing and exits with 1 (V8).
    _Requirements: 6.3, 6.5_

- [x] 7. Map the new places
  - [x] 7.1 In the tree of `docs/PROJECT_MAP.md`, change `└── ENGINEERING_CASE_STUDY.md` to `├── ENGINEERING_CASE_STUDY.md` and add the two lines of `ui-stages/` after it; add the two lines of `ui/` after `│   ├── CLAUDE.md` of `src/` and before `│   └── rag_advanced/`, as the design gives them.
    _Requirements: 7.1, 7.9_
  - [x] 7.2 In the table, change the rows of `CLAUDE.md`, `.gitignore`, `.kiro/specs/` and `src/CLAUDE.md` to the texts of the design, "Table rows, changed"; a cell the design marks "unchanged" stays as it is.
    _Requirements: 7.5, 7.6, 7.7_
  - [x] 7.3 Add the rows of `docs/ui-stages/` after the row of `docs/UI_BRIEF.md`, and of `src/ui/` and `src/ui/CLAUDE.md` after the row of `src/CLAUDE.md`, with the texts of the design, "Table rows, new". The rows of `.kiro/steering/` and `docs/UI_BRIEF.md` stay as they are.
    _Requirements: 7.2, 7.3, 7.4, 7.8, 7.9_
  - [x] 7.4 Check: `git -C /Users/lissdx/dev/ClaudeCode/lesson-07-rag-advanced diff -- docs/PROJECT_MAP.md` shows the four tree lines added, the one tree line changed, the four rows changed and the three rows added, and nothing else (V12).
    _Requirements: 7.1 to 7.9_

- [x] 8. Check the change set and report
  - [x] 8.1 Check: `git -C /Users/lissdx/dev/ClaudeCode/lesson-07-rag-advanced diff --exit-code -- src/rag_advanced tests evals scripts data devenv .agents .claude settings.toml pyproject.toml uv.lock Makefile README.md docs/ENGINEERING_CASE_STUDY.md .kiro/steering/implementation-rules.md .kiro/specs` exits with 0 and prints nothing (V4).
    _Requirements: 3.3, 3.4, 5.4, 9.2_
  - [x] 8.2 Check: the commands of task 1.2 print what task 1.2 recorded for `docs/HOMEWORK_BRIEF.md`, `docs/UI_BRIEF.md` and the stage document; the line of `CLAUDE.md` differs from it only by the lines of task 4.1 (V6).
    _Requirements: 8.2, 8.3, 9.2_
    Note, 2026-12-06: `docs/HOMEWORK_BRIEF.md | 2 ++`, `docs/UI_BRIEF.md | 6 +++---` and the checksum `761c0df1…c7a4ef` as recorded; `CLAUDE.md | 28`, 15 insertions and 13 deletions against 10 and 10 before: the 5 lines added and 3 removed of the "Code rules" bullet.
  - [x] 8.3 Run `uv --directory /Users/lissdx/dev/ClaudeCode/lesson-07-rag-advanced run pytest`; it passes with the numbers of task 1.1 (V13).
    _Requirements: 9.4_
    Note, 2026-12-06: `709 passed, 32 deselected in 2.54s`.
  - [x] 8.4 Check: `git -C /Users/lissdx/dev/ClaudeCode/lesson-07-rag-advanced status --porcelain` lists, besides the entries of task 1.3, only `M .gitignore`, `M .kiro/steering/specs-from-stages.md`, `M docs/PROJECT_MAP.md`, `M src/CLAUDE.md` and `?? src/ui/` (V14).
    _Requirements: 9.1, 9.3, 9.5_
  - [x] 8.5 Report by "Required report" of the Implementation Agent Rules: the change type and scope; one line for the new owner, `src/ui/CLAUDE.md`, with its responsibility and its readers; every check of tasks 1 to 8 with its command and observed result; for each "Done when" item of the stage, the check that meets it, by the table of Requirement 10; the files of the engineer and the untracked files that predate the build, each group listed apart; any problem outside the stage, not fixed; and that nothing was committed.
    _Requirements: 10.1, 10.2_
