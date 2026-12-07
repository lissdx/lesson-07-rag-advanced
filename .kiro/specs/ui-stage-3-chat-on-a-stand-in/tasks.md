# Tasks: UI stage 3, Chat on a stand-in

Built from [`requirements.md`](requirements.md) and [`design.md`](design.md), both approved on 2026-12-07. Not started.

**Rulings that hold for every task.**

- Every decision is answered A: `thread-extras` (the Thread trimmed; copy and scroll to bottom stay), `access-default` (`employee` at start; the choice stays until reload), `docs-place` (`docs/PROJECT_MAP.md` and the runtime module's head comment), `sample-shape` (one fixed text; its facts are not checked against `data/`), `browser-check` (the engineer checks in their own browser), `sources-display` (the registry's `sources`, one badge per line), `palette-classes` (a colour class of Tailwind's palette takes the theme's colour where the theme has a matching one, else stays; neither brought to the engineer nor a stop), `unused-packages` (`tw-shimmer` removed).
- Requirement 7.4: the build lists no file for UI stage 5 and changes nothing for it.
- The approved requirements are read as "How the approved requirements are read" in the design says: a question of several lines is repeated with its line breaks as spaces; `App.tsx` imports the runtime's provider, not the stand-in or the adapter; displays with no function here go with the controls; the welcome text, the error display without Resume and Refresh, and the code block's copy button stay; `transparent` is not a colour literal; `components.json` is not a page source.

**How the build works.**

- Files are created and changed with the editor tools (Write, Edit), with the texts of the design, copied as they are. Files that a tool writes (`shadcn add`, npm) are changed only by the rules of the design.
- Shell commands use literal absolute paths, no `cd`, no shell variables and no globs, one purpose per call. npm runs with `--prefix`, git with `-C`, make with `-C`, uv with `--directory`. The repository is `/Users/lissdx/dev/ClaudeCode/lesson-07-rag-advanced`, written in full; in the tasks below, `<repo>` stands for it and is written in full in every command.
- A destructive command (`rm`, `rmdir`) runs alone, on a literal path that the step before listed.
- Packages are installed only into `src/ui/node_modules/`, by `shadcn add` from the public npm registry, and removed with `npm uninstall`. No `--force`, no `--legacy-peer-deps`, no global install. The shadcn/ui CLI is the project's own, `4.24.1`, run from `src/ui/node_modules/.bin/shadcn`.
- No model call, no Docker or Weaviate command, no `.env`, no commit or push.
- A check that fails, and every stop of the design's "Error handling", stops the task: the build reports the command and its output, and goes on only on the engineer's word.

## Tasks

- [ ] 1. Record the state before the build
  - [ ] 1.1 Run `uv --directory <repo> run pytest` and record its result line as a note under this task. When it fails, stop: the stage changes no Python code, so the failure is outside it.
    _Requirements: 13.4_
  - [ ] 1.2 Record the output of `git -C <repo> status --porcelain`. Expected, all untracked: the `STOP` files of `stage-1`, `stage-4`, `stage-6` to `stage-11` and `ui-stage-2-frontend-foundation`, `.kiro/specs/store-in-each-chunk-the/` and `.kiro/specs/ui-stage-3-chat-on-a-stand-in/`. Any other entry is reported before the next task.
    _Requirements: 13.1, 13.5_
  - [ ] 1.3 Record the SHA-256 (`shasum -a 256`) of `src/ui/CLAUDE.md`, `src/ui/src/intellij-light-theme.css`, `src/ui/vite.config.ts`, `src/ui/index.html`, `src/ui/components.json`, `src/ui/tsconfig.json`, `src/ui/tsconfig.app.json`, `src/ui/tsconfig.node.json`, `src/ui/src/main.tsx`, `src/ui/src/lib/utils.ts`, `src/ui/src/index.css` and the `Makefile`, in calls of a few paths each.
    _Requirements: 1.6, 2.1, 11.1, 11.2, 13.2_
  - [ ] 1.4 Record the `dependencies` and `devDependencies` of `src/ui/package.json`, `node --version`, `npm --version`, and `du -sh <repo>/src/ui/node_modules`.
    _Requirements: 10.1; non-functional 1_

- [ ] 2. Install the components (design, "What `shadcn add` writes")
  - [ ] 2.1 Run `<repo>/src/ui/node_modules/.bin/shadcn --version`, which prints `4.24.1`, and `<repo>/src/ui/node_modules/.bin/shadcn add --help`; record the flags for the working folder and for skipping the confirmation. When the help names other flags than `-c` and `--yes`, use its own and note it; when no flag lets `add` run without a question, stop.
    _Requirements: 10.4_
  - [ ] 2.2 Run `<repo>/src/ui/node_modules/.bin/shadcn add -c <repo>/src/ui --yes @assistant-ui/thread @assistant-ui/sources select label`. It exits with 0. When it asks a question it cannot get answered, or fails, stop (design, "Error handling" 1).
    _Requirements: 1.2, 3.3_
  - [ ] 2.3 Record `git -C <repo> status --porcelain -uall -- src/ui` and `git -C <repo> diff -- src/ui/package.json src/ui/src/index.css src/ui/components.json`. Check, and stop on a miss (design, "Error handling" 1 and 2): every new file lies under `src/ui/src/components/`, `src/ui/src/hooks/` or `src/ui/src/lib/`; no tracked file changed besides `package.json`, `package-lock.json` and `index.css`; `components.json` has no diff; the new direct dependencies are `@assistant-ui/react-markdown`, `remark-gfm` and `tw-shimmer`, each at an exact version, and no version of an earlier entry changed. Record each new file with the item it came from, and each line `index.css` gained.
    _Requirements: 1.2, 1.6, 10.1, 10.2_
  - [ ] 2.4 Record the versions `shadcn add` wrote; when one differs from design F7 (`0.14.26`, `4.0.1`, `0.4.14`), note it for the report.
    _Requirements: 10.1, 10.2_

- [ ] 3. Trim the supplied components (design, "`thread.aui.tsx` (trimmed)" and "`sources.aui.tsx` (trimmed)")
  - [ ] 3.1 In `src/ui/src/components/assistant-ui/elements/thread.aui.tsx`, remove every part of the design's table, row by row, with the imports, icons and helpers that only those parts use. Give `ComposerPrimitive.Input` `cancelOnEscape={false}`; take the `AuiIf` from around the send button; replace `messageGroupBy` with `groupPartByType({ source: ["group-sources"] })`. Leave the rest as supplied.
    _Requirements: 1.4, 4.4, 5.2_
  - [ ] 3.2 In the same file, add the cases `"group-sources"` and `"source"` of the design to `AssistantMessage`'s `switch`, and import `Sources` from `@/components/assistant-ui/elements/sources.aui`.
    _Requirements: 9.3_
  - [ ] 3.3 In `src/ui/src/components/assistant-ui/elements/sources.aui.tsx`, keep `DocumentSourceIcon`, `SourceTitle` without `max-w-37.5 truncate`, `SourcesImpl` with its `document` branch only, and `Sources`; remove the rest of the design's list.
    _Requirements: 6.2, 9.3_
  - [ ] 3.4 Check: `grep -n -E 'ActionBarPrimitive\.(Edit|Reload|RefreshRun|Resume|ExportMarkdown|Feedback)|ActionBarMorePrimitive|BranchPicker|ComposerPrimitive\.(Cancel|Dictate|StopDictation|AttachmentDropzone|Resume)|Attachment|Suggestion|LoadEarlier|Spoken|EditComposer' <repo>/src/ui/src/components/assistant-ui/elements/thread.aui.tsx` prints nothing; `grep -n cancelOnEscape` on the same file prints `cancelOnEscape={false}`.
    _Requirements: 1.4, 4.4_

- [ ] 4. Write the modules of ours (design, "The files")
  - [ ] 4.1 Create `src/ui/src/query/query-contract.ts` with the text of the design.
    _Requirements: 3.1, 3.7, 7.1, 8.6_
  - [ ] 4.2 Create `src/ui/src/query/query-stand-in.ts` with the text of the design.
    _Requirements: 6.1 to 6.6, 8.1 to 8.6_
  - [ ] 4.3 Create `src/ui/src/runtime/access-level-run-config.ts` with the text of the design.
    _Requirements: 3.2, 3.4, 3.5, 3.7_
  - [ ] 4.4 Create `src/ui/src/runtime/query-runtime-provider.tsx` with the text of the design, its head comment included.
    _Requirements: 1.3, 4.8, 7.2, 12.3_
  - [ ] 4.5 Create `src/ui/src/components/access-level-select.tsx` with the text of the design. Take the props of `SelectTrigger` from the installed `src/ui/src/components/ui/select.tsx`; leave out a prop it lacks, and note it.
    _Requirements: 3.1 to 3.4, 3.6_
  - [ ] 4.6 Replace `src/ui/src/App.tsx` with the text of the design.
    _Requirements: 1.1, 7.3_

- [ ] 5. Remove what does not stay, and apply the colour rule
  - [ ] 5.1 For each file recorded in 2.3, search `<repo>/src/ui/src` for an import of its module path. Mark it "stays" when a module that `App.tsx` reaches imports it, else "removed"; repeat until no mark changes, since a file imported only by removed files is removed too. Record the list. Expected: the "Stays" column of the design's table.
    _Requirements: 1.5_
  - [ ] 5.2 Remove each file marked "removed" with `rm` on its literal path, one call each; then `rmdir` each folder the removals left empty, one call each.
    _Requirements: 1.5_
  - [ ] 5.3 Run `npm --prefix <repo>/src/ui uninstall tw-shimmer`. Check: `grep -c tw-shimmer <repo>/src/ui/package.json` prints `0`; `grep -c 'node_modules/tw-shimmer' <repo>/src/ui/package-lock.json` prints `0`.
    _Requirements: 10.2_
  - [ ] 5.4 In `src/ui/src/index.css`, remove every line that 2.3 recorded as gained for an item that 5.1 removed (such as an import of `tw-shimmer`); keep the lines a kept item needs. Record each line and its outcome.
    _Requirements: 10.2, 13.1_
  - [ ] 5.5 Search the files under `src/ui/src` except the theme file for the colour classes of Tailwind's palette, with the pattern of design V8. Apply decision `palette-classes` by its table: a class of a mapped family takes the theme variable (shade gone, opacity kept, a light background tint at `/10`, any prefix kept); a class of an unmapped family stays. Record each change and each class that stays, with its file. Expected among them: `dark:text-red-200` becomes `dark:text-destructive` in the Thread; its amber "stale" classes stay.
    _Requirements: 2.2_
  - [ ] 5.6 Search the same files for colour literals (`#[0-9a-fA-F]{3,8}\b`, `rgba?\(`, `hsla?\(`, `oklch\(`) and for named colours (`-w` `white|black|red|gray|grey|blue|green|yellow|orange|purple|silver` outside class names); a literal stops the build (design, "Error handling" 3). Search them for `var\(--[a-z0-9-]+\)` and for the classes `sidebar` and `chart-1` to `chart-5`: each variable must be defined in the theme file or `index.css`, or set by the same component (such as the Thread's `--composer-bg`); one that is not stops the build (Requirement 2.1).
    _Requirements: 2.1, 2.2_

- [ ] 6. Build, and install from the lockfile
  - [ ] 6.1 `make -C <repo> build` exits with 0. A type error from an import that the trim left unused is fixed by removing that import; any other type error in supplied code stops the build (design F9.3).
    _Requirements: 11.3_
  - [ ] 6.2 Record the SHA-256 of `src/ui/package.json` and `src/ui/package-lock.json`; `make -C <repo> ui-setup` exits with 0; both SHA-256 are unchanged; `make -C <repo> build` exits with 0 again.
    _Requirements: 10.1, 11.1, 11.3_
  - [ ] 6.3 `npm --prefix <repo>/src/ui ls --all` exits with 0.
    _Requirements: 10.1_
  - [ ] 6.4 Quote `dependencies` and `devDependencies` of `src/ui/package.json`: every version exact; the entries of 1.4 plus `@assistant-ui/react-markdown` and `remark-gfm`. `grep -n -E '"(ai|openai|eventsource-parser|tw-shimmer|react-router|react-router-dom|axios|redux|@reduxjs/toolkit|vitest|jest|assistant-cloud)"|"@ai-sdk/|"@anthropic-ai/|"@assistant-ui/react-ai-sdk"' <repo>/src/ui/package.json` prints nothing.
    _Requirements: 10.1, 10.3, 10.5_
  - [ ] 6.5 Record `du -sh <repo>/src/ui/node_modules`.
    _Requirements: non-functional 1_

- [ ] 7. Checks without a browser (design V6 to V10, V3)
  - [ ] 7.1 V6: `grep -rn query-stand-in <repo>/src/ui/src` finds `runtime/query-runtime-provider.tsx` only.
    _Requirements: 7.2, 7.3_
  - [ ] 7.2 V7: `grep -rn -E 'fetch|XMLHttpRequest|WebSocket|EventSource|sendBeacon|https?://' <repo>/src/ui/src <repo>/src/ui/index.html` finds the source URL of the theme file only; a match in a comment is quoted and checked to be no call. `grep -rn -E 'localStorage|sessionStorage|indexedDB|document\.cookie' <repo>/src/ui/src` prints nothing.
    _Requirements: 4.9, 6.2_
  - [ ] 7.3 V8: rerun the searches of 5.5 and 5.6 on the final files: no class of a mapped family, the classes that stay as 5.5 recorded them, no colour literal; the SHA-256 of the theme file equals 1.3's.
    _Requirements: 2.1, 2.2_
  - [ ] 7.4 V9: rerun the search of 3.4 on `<repo>/src/ui/src`: nothing; `cancelOnEscape={false}` in the Thread.
    _Requirements: 1.4, 4.4_
  - [ ] 7.5 V10: quote `STAND_IN_WAIT_MS` (`1500`), `SAMPLE_SOURCES` (two files of `handbook/`) and the demonstration line of `query-stand-in.ts`.
    _Requirements: 6.4, 8.1, 8.4, 8.5_
  - [ ] 7.6 V3: list every file under `src/ui/src/components/` and `src/ui/src/hooks/`; each is imported by another module under `src/ui/src/`.
    _Requirements: 1.5_

- [ ] 8. Documentation (design, "`docs/PROJECT_MAP.md`")
  - [ ] 8.1 In `docs/PROJECT_MAP.md`, add `ui-stage-3-chat-on-a-stand-in.md` under `docs/ui-stages/` in the tree, and the folders and files of the design under `src/ui/src/`, fitted to the files that 5.1 kept; change the three rows and add the four rows of the design, the component and hook rows naming the files that stayed. Change nothing else in the map.
    _Requirements: 12.1, 12.2, 12.4_
  - [ ] 8.2 V12: quote the new lines from `git -C <repo> diff -- docs/PROJECT_MAP.md` and the head comment of `runtime/query-runtime-provider.tsx`.
    _Requirements: 12.1 to 12.3_

- [ ] 9. Check the change set (design V1, V11)
  - [ ] 9.1 `git -C <repo> diff --exit-code -- src/rag_advanced tests evals scripts data devenv .agents .claude .kiro/steering settings.toml pyproject.toml uv.lock` exits with 0; so does `git -C <repo> diff --exit-code -- Makefile README.md CLAUDE.md src/CLAUDE.md src/ui/CLAUDE.md docs/UI_BRIEF.md docs/HOMEWORK_BRIEF.md docs/ENGINEERING_CASE_STUDY.md docs/ui-stages .kiro/specs/ui-stage-1-repository-preparation .kiro/specs/ui-stage-2-frontend-foundation`.
    _Requirements: 11.1, 12.5, 13.2_
  - [ ] 9.2 The SHA-256 of every file of 1.3 except `index.css` equals 1.3's.
    _Requirements: 1.6, 2.1, 11.2, 13.2_
  - [ ] 9.3 `git -C <repo> status --porcelain` lists, besides the entries of 1.2: ` M docs/PROJECT_MAP.md`, ` M src/ui/package.json`, ` M src/ui/package-lock.json`, ` M src/ui/src/App.tsx`, ` M src/ui/src/index.css` only when 5.4 kept a line, and the new folders under `src/ui/src/`; no `node_modules/`, `dist/` or `*.tsbuildinfo`. `git -C <repo> check-ignore src/ui/node_modules src/ui/dist` prints both. When a generated file is not ignored, add its pattern under "# Frontend (src/ui/)" in `.gitignore` and repeat.
    _Requirements: 11.4, 13.1, 13.5_
  - [ ] 9.4 `uv --directory <repo> run pytest` prints the counts of 1.1.
    _Requirements: 13.4_

- [ ] 10. The dev server and the engineer's browser check (design V13, V14)
  - [ ] 10.1 Start `make -C <repo> dev` as a background task. `lsof -nP -iTCP:5173 -sTCP:LISTEN` shows `127.0.0.1:5173`; `curl -s http://127.0.0.1:5173/` holds `<title>NovaOps RAG</title>`.
    _Requirements: 11.2_
  - [ ] 10.2 Stop and ask the engineer to open `http://127.0.0.1:5173` in their own browser and report each of the 13 lines of the design, "The engineer's browser check (V14)", copied into the message as they are. The build uses no browser of its own.
    _Requirements: 14.2_
  - [ ] 10.3 Record the engineer's words for each line as a note under this task, and claim no line the engineer did not report. Then stop the dev server's background task; `lsof -nP -iTCP:5173 -sTCP:LISTEN` prints nothing.
    _Requirements: 14.2_

- [ ] 11. Report
  - [ ] 11.1 Report by "Required report" of the Implementation Agent Rules: the change type and scope; one line for each new owner (`query-contract.ts`, `query-stand-in.ts`, `access-level-run-config.ts`, `query-runtime-provider.tsx`, `access-level-select.tsx`, the trimmed Thread, the trimmed `sources`) with its responsibility and its readers; every check of tasks 1 to 10 with its command and observed result; for each "Done when" item, the check that meets it, by the table of Requirement 14.1; the full path of every file written, changed or removed; the packages added and removed, with their versions and reasons; the colour classes taken from the theme and those that stayed (5.5); the lines of `index.css` (5.4); the size of `src/ui/node_modules/` before and after; and that nothing was committed.
    _Requirements: 14.1, 14.3_
  - [ ] 11.2 List apart, without changing them: the files untracked before the build (1.2); and every mismatch found in `docs/UI_BRIEF.md`, `README.md` or a stage document, with its line and a proposed wording: at least `docs/UI_BRIEF.md`, section 9 ("UI stage 3 is next"), and its sections 4.2 and 8, which name `useExternalStoreRuntime` for the official example while the page uses `LocalRuntime`.
    _Requirements: 12.5, 13.5, 14.3_
