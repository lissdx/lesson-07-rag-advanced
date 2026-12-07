# Tasks: UI stage 4, Stage log on a stand-in

Built from [`requirements.md`](requirements.md), approved on 2026-12-07 and then changed with the stage document (commit `51ea8b7`) and the engineer's answers, and [`design.md`](design.md), approved on 2026-12-07. Built and accepted by the engineer on 2026-12-07; committed and pushed by the engineer as `baa0f3a` on `main`; nothing committed by the build.

**Rulings that hold for every task.**

- The decisions, as answered by the engineer: `sample-steps` A (the six processors of a default run); `demo-marking` A (the run carries the line; the log shows it in each run, below the start line); `step-pacing` A (each step's wait is its sample duration); `run-numbering` A, with the engineer's word (the page numbers its runs, counting the starts since the page opened, not the runs kept); `end-line` B ("Run *n* ended"); `log-state-owner` A (React state of `QueryRuntimeProvider`, `runtime/stage-log-state.ts`); `sample-run-form` B (`SAMPLE_RUN` in `query-stand-in.ts`); `line-cap-check` A (a one-off Node script outside the repository). Carried over from UI stage 3: `docs-place` A and `browser-check` A.
- Requirement 5.7: the build lists no file for UI stage 5 and changes nothing for it.
- The requirements are read as "How the requirements are read" in the design says: the line of `demo-marking` is a `note` report; the supplied `hooks/use-copy-to-clipboard.ts` keeps its own timer; the durations are the sample's, not measured; the step names are written once in `SAMPLE_RUN` and checked against the handlers; a run's number is `startCount + 1`; the cap drops the oldest runs whole after every report, never the last run; the end of the log is brought into view after every report; the keyboard gets a line of the browser check.

**How the build works.**

- Files are created and changed with the editor tools (Write, Edit), with the texts of the design, copied as they are. Files that a tool writes (`shadcn add`) are changed only by the rules of the design.
- Shell commands use literal absolute paths, no `cd`, no shell variables and no globs, one purpose per call. npm runs with `--prefix`, git with `-C`, make with `-C`, uv with `--directory`. The repository is `/Users/lissdx/dev/ClaudeCode/lesson-07-rag-advanced`, written in full; in the tasks below, `<repo>` stands for it and is written in full in every command. `<scratch>` stands for the session's scratch folder, outside the repository, written as its literal path.
- No package is installed or removed. No `--force`, no `--legacy-peer-deps`, no global install. The shadcn/ui CLI is the project's own, `4.24.1`, run from `src/ui/node_modules/.bin/shadcn`.
- No model call, no Docker or Weaviate command, no `.env`, no commit or push.
- A check that fails, and every stop of the design's "Error handling", stops the task: the build reports the command and its output, and goes on only on the engineer's word.

## Tasks

- [x] 1. Record the state before the build
  - [x] 1.1 Run `uv --directory <repo> run pytest` and record its result line as a note under this task. When it fails, stop: the stage changes no Python code, so the failure is outside it.
    _Requirements: 10.4_
    Note, 2026-12-07: `709 passed, 32 deselected in 2.54s`.
  - [x] 1.2 Record `git -C <repo> rev-parse HEAD`, the base of the change set, and the output of `git -C <repo> status --porcelain`. Expected, all untracked: the `STOP` files of `stage-1`, `stage-4`, `stage-6` to `stage-11`, `ui-stage-2-frontend-foundation` and `ui-stage-3-chat-on-a-stand-in`, and `.kiro/specs/store-in-each-chunk-the/`; and this spec's own files, tracked or not. Any other entry is reported before the next task.
    _Requirements: 10.1, 10.5_
    Note, 2026-12-07: `HEAD` is `dc88c21c866192a6a82d36021764745d9008d9a6` ("UI stage 4: settle the design of the stage log with the runs of the page"). `??`: the ten `STOP` files (`stage-1`, `stage-10`, `stage-11`, `stage-4`, `stage-6` to `stage-9`, `ui-stage-2-frontend-foundation`, `ui-stage-3-chat-on-a-stand-in`) and `.kiro/specs/store-in-each-chunk-the/`; this spec's own files: ` M .spec-state.json`, `?? tasks.md`. No other entry.
  - [x] 1.3 Record the SHA-256 (`shasum -a 256`), in calls of a few paths each, of: `src/ui/CLAUDE.md`, `src/ui/package.json`, `src/ui/package-lock.json`, `src/ui/components.json`, `src/ui/index.html`, `src/ui/tsconfig.json`, `src/ui/tsconfig.app.json`, `src/ui/tsconfig.node.json`, `src/ui/src/main.tsx`, `src/ui/src/index.css`, `src/ui/src/intellij-light-theme.css`, `src/ui/src/lib/utils.ts`, `src/ui/src/hooks/use-copy-to-clipboard.ts`, `src/ui/src/runtime/access-level-run-config.ts`, `src/ui/src/components/access-level-select.tsx`, the four files of `src/ui/src/components/assistant-ui/elements/`, the five files of `src/ui/src/components/ui/`, and the `Makefile`.
    _Requirements: 2.1, 6.1, 7.1, 8.1, 10.2_
    Note, 2026-12-07: `src/ui/CLAUDE.md` `564a49b8…8dd9e7`; `package.json` `bdc32467…61918d`; `package-lock.json` `2405af43…08be8`; `components.json` `772f2220…19fc`; `index.html` `01aa36fe…e7aa`; `tsconfig.json` `23c57da2…3680`; `tsconfig.app.json` `fdf431a4…f0ed`; `tsconfig.node.json` `d366cc08…45e8`; `main.tsx` `6e9e5807…61ad2`; `index.css` `8e7ad894…7b20`; theme `ee641820…a92629`; `lib/utils.ts` `14300d75…e8a7`; `hooks/use-copy-to-clipboard.ts` `1f3b8a1b…12c0a`; `runtime/access-level-run-config.ts` `7222386b…9edc`; `components/access-level-select.tsx` `5de51e1e…2cf2`; `elements/thread.aui.tsx` `7ce2b0d2…2966`; `elements/markdown-text.tsx` `23cb6620…b725`; `elements/sources.aui.tsx` `6a0e1976…6d56`; `elements/tooltip-icon-button.tsx` `1ec2af97…7868`; `ui/badge.tsx` `c4400e5e…42e4`; `ui/button.tsx` `08e5f878…e366`; `ui/label.tsx` `344bde38…0c00`; `ui/select.tsx` `d0ea3b62…7fc3`; `ui/tooltip.tsx` `fc4380a5…c037`; `Makefile` `ca463f1f…656f`.
  - [x] 1.4 Record `node --version`, `npm --version`, and `du -sh <repo>/src/ui/node_modules`. Node must be `v26.0.0` or another version that strips TypeScript types without a flag; when it is not, report it before task 8.
    _Requirements: non-functional 1_
    Note, 2026-12-07: Node.js `v26.0.0`, npm `11.12.1`; `node_modules` `269M`.
  - [x] 1.5 Run `make -C <repo> build` and record its exit code and its warnings: the `__dirname` warning naming `vite.config.ts:11:25` and the chunk-size warning (design, F4).
    _Requirements: 8.3, 8.4_
    Note, 2026-12-07: exit 0; `✓ 3263 modules transformed`; CSS 44.75 kB, JS 1,098.87 kB; `built in 269ms`. Two warnings: "(!) Your Vite config uses features that are unsupported by `configLoader: 'native'` … `__dirname` (vite.config.ts:11:25). Use `import.meta.dirname` instead", and "(!) Some chunks are larger than 500 kB after minification".

- [x] 2. Remove the warning of `vite.config.ts` (design, "`vite.config.ts` (changed)", F4)
  - [x] 2.1 In `src/ui/vite.config.ts`, change line 11 to `'@': path.resolve(import.meta.dirname, './src'),`. Nothing else in the file changes.
    _Requirements: 8.2, 8.4_
    Note, 2026-12-07: line 11 changed with the editor; no other line.
  - [x] 2.2 Run `make -C <repo> build`. It exits with 0 and prints no line naming `vite.config.ts`; the chunk-size warning is recorded, not fixed (V1). When the build fails or still warns about `vite.config.ts`, stop (design, "Error handling" 2).
    _Requirements: 8.3, 8.4_
    Note, 2026-12-07: exit 0; `✓ 3263 modules transformed`, `built in 418ms`; no line names `vite.config.ts`. The chunk-size warning stays (JS 1,098.87 kB).

- [x] 3. Install the scroll area (design, "What `shadcn add` writes", F3)
  - [x] 3.1 Run `<repo>/src/ui/node_modules/.bin/shadcn --version`, which prints `4.24.1`.
    _Requirements: 7.4_
    Note, 2026-12-07: `4.24.1`.
  - [x] 3.2 Run `<repo>/src/ui/node_modules/.bin/shadcn add -c <repo>/src/ui --yes scroll-area`. It exits with 0. When it asks a question it cannot get answered, or fails, stop (design, "Error handling" 1).
    _Requirements: 1.10_
    Note, 2026-12-07: exit 0, no question: "✔ Checking registry.", "✔ Created 1 file: src/components/ui/scroll-area.tsx".
  - [x] 3.3 Record `git -C <repo> status --porcelain -uall -- src/ui` and `git -C <repo> diff --stat -- src/ui`. Check, and stop on a miss (design, "Error handling" 1 and 3): the one new file is `src/ui/src/components/ui/scroll-area.tsx`; it imports `cn` from `@/lib/utils` and `ScrollArea` from `radix-ui`; its colour classes name only `border` and `ring`; `package.json`, `package-lock.json`, `components.json` and `index.css` have no diff (V3).
    _Requirements: 1.10, 2.1, 7.1, 7.2_
    Note, 2026-12-07: `?? src/ui/src/components/ui/scroll-area.tsx` and ` M src/ui/vite.config.ts` (task 2) only; `diff --stat`: `src/ui/vite.config.ts | 2 +-`, nothing else; so `package.json`, `package-lock.json`, `components.json` and `index.css` have no diff. The file imports `ScrollArea` from `radix-ui`. Its colour classes: `focus-visible:ring-ring/50`, `bg-border`, and `data-horizontal:border-t-transparent`, `data-vertical:border-l-transparent`; `transparent` holds no colour value, as UI stage 3 read it (its design, reading 5). Deviation from the design's text, not a stop: it imports `cn` from `"cn"`, not from `@/lib/utils`. That is the registry's import for the `radix-nova` style, as in the supplied `label.tsx`, `button.tsx`, `tooltip.tsx` and `select.tsx`; `lib/utils.ts` is `export { cn } from "cn"`, the same function. None of "Error handling" 1 to 3 covers it, and the design says the file "stays as supplied", so it stays unchanged; the report lists the deviation.

- [x] 4. The contract and the stand-in (design, "`query/query-contract.ts`", "`query/query-stand-in.ts`")
  - [x] 4.1 In `src/ui/src/query/query-contract.ts`, add `QueryStep`, `QueryRunReport` and `QueryRunReportListener` after `QueryAnswer`, with the design's text, and add the design's sentence to the head comment. Nothing else changes.
    _Requirements: 5.6, 1.11_
    Note, 2026-12-07: the three types added with the design's text; the head comment gains the sentence, wrapped over two lines as the comment's other lines are.
  - [x] 4.2 In `src/ui/src/query/query-stand-in.ts`, replace the head comment, `STAND_IN_WAIT_MS`, `SAMPLE_SOURCES`, `SAMPLE_BODY` and `answerQuery` with the design's head comment, `SAMPLE_RUN`, `answerQuery` and `waitFor`. `demonstrationLine` and `literalMarkdown` stay as they are.
    _Requirements: 3.1, 3.3 to 3.8, 3.10, 3.11, 6.2_
    Note, 2026-12-07: written with the design's text; `demonstrationLine` and `literalMarkdown` are character for character those of UI stage 3.
  - [x] 4.3 Check V12: the lines of `SAMPLE_RUN.answerBody` and the names of `SAMPLE_RUN.answerSources` equal `SAMPLE_BODY` and `SAMPLE_SOURCES` of `git -C <repo> show 5b9e67a:src/ui/src/query/query-stand-in.ts`, line for line. Quote both.
    _Requirements: 3.5_
    Note, 2026-12-07: equal. Both hold, in this order: `'A real answer states each fact with the document it came from, as this sample does.'`, `''`, `'**Severance** follows a formula [handbook/severance.md]:'`, `''`, `'- 4 weeks of base pay [handbook/severance.md];'`, `'- 2 more weeks for each completed year of service [handbook/severance.md];'`, `'- at most 16 weeks in total [handbook/severance.md].'`, `''`, `'How a promotion is decided is described in the career guide [handbook/making-a-career.md].'`, joined with `'\n'`; sources `['handbook/severance.md', 'handbook/making-a-career.md']` in both.
  - [x] 4.4 Check V11: run `grep -rn 'name="' <repo>/src/rag_advanced/query/query_pipeline/processors --include='*_handler.py'` and read lines 239 to 257 of `<repo>/src/rag_advanced/query/main.py`; the six names of `SAMPLE_RUN.steps` are the names of F1, in F1's order; each duration is at least 300 ms, and their sum is 3,800 ms; `answerQuery` reports the start, the note, the steps and the end, in that order, then returns the answer. Quote the lines.
    _Requirements: 3.1 to 3.4, 3.11_
    Note, 2026-12-07: `grep` found the seven names: `query_embedding_processor_handler.py:19` `name="query-embedding"`, `subject_planning_processor_handler.py:44` `name="subject-planning"`, `retrieval_processor_handler.py:31` `name="retrieval"`, `reranking_processor_handler.py:19` `name="reranking"`, `answering_processor_handler.py:14` `name="answering"`, `citation_processor_handler.py:19` `name="citation"`, and `query_rewriting_processor_handler.py:16` `name="query-rewriting"`, left out by `sample-steps` A. `main.py` 240 to 256: `if query_defaults.rewriting:` adds `QueryRewritingProcessorHandler`; then `QueryEmbeddingProcessorHandler` (245), `SubjectPlanningProcessorHandler` (247), `RetrievalProcessorHandler` (253), `RerankingProcessorHandler` (254), `AnsweringProcessorHandler` (255), `CitationProcessorHandler` (256). `SAMPLE_RUN.steps`: the same six in that order, 400, 300, 500, 900, 1400 and 300 ms: each at least 300, sum 3,800. `answerQuery`: `start`, `note`, the steps in a loop, each after `waitFor`, `end`, then `return`.

- [x] 5. The log's state and the runtime module (design, "`runtime/stage-log-state.ts`", "`runtime/query-runtime-provider.tsx`")
  - [x] 5.1 Write `src/ui/src/runtime/stage-log-state.ts` with the design's text.
    _Requirements: 4.6, 4.9, 4.10, 5.4, 5.9, 9.3_
    Note, 2026-12-07: written with the design's text.
  - [x] 5.2 In `src/ui/src/runtime/query-runtime-provider.tsx`, replace the head comment, the imports from `react`, and `queryChatModelAdapter` and `QueryRuntimeProvider` with the design's text; add the imports of `QueryRunReportListener` and of `stage-log-state`. `newestQuestion`, `answerParts` and the other imports of UI stage 3 stay as they are.
    _Requirements: 4.1, 4.2, 4.4, 5.1, 5.2, 5.5, 9.3_
    Note, 2026-12-07: the diff against `HEAD` changes the head comment, the `react` import, the `query-contract` import (gains `QueryRunReportListener`), adds the `stage-log-state` import, replaces `queryChatModelAdapter` with `createQueryChatModelAdapter`, and changes the body of `QueryRuntimeProvider`; `newestQuestion`, `answerParts` and the other imports have no diff.

- [x] 6. The log's component and the page (design, "`components/stage-log.tsx`", "`App.tsx`")
  - [x] 6.1 Write `src/ui/src/components/stage-log.tsx` with the design's text.
    _Requirements: 1.1 to 1.9, 1.11 to 1.13, 2.2, 5.3_
    Note, 2026-12-07: written with the design's text.
  - [x] 6.2 In `src/ui/src/App.tsx`, import `StageLog` from `@/components/stage-log` and add `<StageLog />` after the Thread's box, inside `main`, as the design shows. Nothing else changes.
    _Requirements: 1.1, 1.5_
    Note, 2026-12-07: one import line and `<StageLog />` after the Thread's `div`; no other line.

- [x] 7. Build and search (design, "Verification plan")
  - [x] 7.1 Run `make -C <repo> build`: exit 0, no type error, no line naming `vite.config.ts`; record the chunk-size warning (V1). Run `npm --prefix <repo>/src/ui ls --all`: exit 0. The SHA-256 of `package.json` and `package-lock.json` equal 1.3's (V2).
    _Requirements: 7.1 to 7.5, 8.3, 8.4_
    Note, 2026-12-07: `make build` exit 0, no type error; `✓ 3266 modules transformed`; CSS 47.32 kB, JS 1,116.44 kB; `built in 393ms`; no line names `vite.config.ts`; the chunk-size warning stays. `npm ls --all --silent` exit 0. `package.json` `bdc32467…61918d` and `package-lock.json` `2405af43…08be8`, equal to 1.3's.
  - [x] 7.2 The SHA-256 of the theme file equals 1.3's (V4).
    _Requirements: 2.1_
    Note, 2026-12-07: `ee641820…a92629`, equal.
  - [x] 7.3 Search the new and changed modules of this stage (`components/stage-log.tsx`, `components/ui/scroll-area.tsx`, `runtime/stage-log-state.ts`, `runtime/query-runtime-provider.tsx`, `query/query-contract.ts`, `query/query-stand-in.ts`, `App.tsx`) for `#[0-9a-fA-F]{3,8}\b`, `rgb(`, `hsl(`, `oklch(`, the colour classes of Tailwind's palette (`-(red|orange|amber|yellow|lime|green|emerald|teal|cyan|sky|blue|indigo|violet|purple|fuchsia|pink|rose|slate|gray|zinc|neutral|stone)-[0-9]`) and `dark`. None is found (V5).
    _Requirements: 2.2, 2.3_
    Note, 2026-12-07: `grep -n -E` over the seven files printed nothing.
  - [x] 7.4 Search `<repo>/src/ui/src` for `fetch(`, `XMLHttpRequest`, `WebSocket`, `EventSource`, `sendBeacon`, `http://` and `https://`. None is found (V6).
    _Requirements: 3.9_
    Note, 2026-12-07: one line: `intellij-light-theme.css:5`, ` * https://github.com/kirodotdev/KiroCrew/blob/d8aee993…/website/src/styles/theme-palettes.css#L627-L651`, the palette's source in a comment, which UI stage 3 found and recorded the same way (its task 7.2). It is no call and no URL the page requests (Requirement 3.9), and the theme file is unchanged (7.2). Deviation from this task's text, which expected none; not a stop. No call was found.
  - [x] 7.5 Search `<repo>/src/ui/src` for `localStorage`, `sessionStorage`, `indexedDB` and `document.cookie`. None is found (V7).
    _Requirements: 4.8_
    Note, 2026-12-07: printed nothing.
  - [x] 7.6 Search `<repo>/src/ui/src` for `query-stand-in` and `createQueryChatModelAdapter`. Found only in `runtime/query-runtime-provider.tsx` (V8).
    _Requirements: 5.5_
    Note, 2026-12-07: three lines, all in `runtime/query-runtime-provider.tsx`: 21 (`import { answerQuery } from '@/query/query-stand-in'`), 25 (the definition) and 59 (the `useMemo` call).
  - [x] 7.7 Search `components/stage-log.tsx` and `runtime/stage-log-state.ts` for `setTimeout`, `setInterval` and `requestAnimationFrame`: none. Search `<repo>/src/ui/src` for the three: found only in `query/query-stand-in.ts` and the supplied `hooks/use-copy-to-clipboard.ts` (V9).
    _Requirements: 5.3_
    Note, 2026-12-07: the search of `src/ui/src` found `hooks/use-copy-to-clipboard.ts:13` and `:44` and `query/query-stand-in.ts:58` (`setTimeout(resolve, durationMs)`) only; so none in the two files.
  - [x] 7.8 Quote, from the runtime module and `stage-log-state.ts`: the one `answerQuery` call in `run`, with `stageLogDispatch` as its listener; `answerParts`, whose parts are text and `source` only; the `startCount + 1` of a start; `withinLineCap` applied in `stageLogReducer`. Confirm that `components/stage-log.tsx` drops and counts no run (V10).
    _Requirements: 4.10, 5.1, 5.2, 5.9_
    Note, 2026-12-07: `query-runtime-provider.tsx:28` `const answer = await answerQuery(`, with `runReportListener,` (30), the parameter that `:59` fills with `stageLogDispatch`; `:46` `{ type: 'text', text: answer.text }` and `:48` `type: 'source' as const`, the only parts. `stage-log-state.ts:45` `number: stageLog.startCount + 1,`; `:39` `return withinLineCap(withReport(stageLog, report))`. `stage-log.tsx` holds no `slice`, `filter`, `splice`, `length`, `STAGE_LOG_MAX_LINES` or `startCount`.
  - [x] 7.9 The SHA-256 of every file of 1.3 equals 1.3's. The chat's components, the selector and the run configuration do not change.
    _Requirements: 6.1, 8.1, 10.2_
    Note, 2026-12-07: all 25 equal to 1.3's.

- [x] 8. Check the cap (design, V18; decision `line-cap-check` A)
  - [x] 8.1 Write `<scratch>/stage-log-cap-check.mjs`, outside the repository, with this text; it is not part of the project and is not copied into it:

    ```js
    // Checks the cap of the stage log (UI stage 4, design V18). Not part of the project.
    import {
      EMPTY_STAGE_LOG,
      STAGE_LOG_MAX_LINES,
      stageLogReducer,
    } from '/Users/lissdx/dev/ClaudeCode/lesson-07-rag-advanced/src/ui/src/runtime/stage-log-state.ts'

    const STEP_NAMES = ['query-embedding', 'subject-planning', 'retrieval', 'reranking', 'answering', 'citation']
    const RUN_COUNT = 60

    function lineCount(stageLog) {
      return stageLog.runs.reduce(
        (count, run) => count + 1 + (run.note === null ? 0 : 1) + run.steps.length + (run.ended ? 1 : 0),
        0,
      )
    }

    let stageLog = EMPTY_STAGE_LOG
    let mostLines = 0
    for (let runIndex = 1; runIndex <= RUN_COUNT; runIndex += 1) {
      const reports = [
        { kind: 'start', accessLevel: 'employee', question: `question ${runIndex}` },
        { kind: 'note', text: 'note' },
        ...STEP_NAMES.map((name) => ({ kind: 'step', step: { name, durationMs: 300 } })),
        { kind: 'end' },
      ]
      for (const report of reports) {
        stageLog = stageLogReducer(stageLog, report)
        mostLines = Math.max(mostLines, lineCount(stageLog))
      }
    }
    const numbers = stageLog.runs.map((run) => run.number)
    console.log(
      JSON.stringify({
        cap: STAGE_LOG_MAX_LINES,
        mostLines,
        finalLines: lineCount(stageLog),
        runCount: stageLog.runs.length,
        firstNumber: numbers[0],
        lastNumber: numbers.at(-1),
        distinctNumbers: new Set(numbers).size,
        wholeRuns: stageLog.runs.every((run) => run.note !== null && run.steps.length === 6 && run.ended),
        startCount: stageLog.startCount,
      }),
    )
    ```

    _Requirements: 11.3_
    Note, 2026-12-07: written with this text to `/Users/lissdx/.kiro/crew-original/scratch/6a48b198/stage-log-cap-check.mjs`, the session's scratch folder; nothing copied into the repository.
  - [x] 8.2 Run `node <scratch>/stage-log-cap-check.mjs`. Expected output, one line: `{"cap":500,"mostLines":500,"finalLines":495,"runCount":55,"firstNumber":6,"lastNumber":60,"distinctNumbers":55,"wholeRuns":true,"startCount":60}`. Record the command and its output. When Node cannot run the script, or its output differs, stop (design, "Error handling" 6); no other check replaces it.
    _Requirements: 4.9, 4.10, 5.9, 11.3_
    Note, 2026-12-07: `node /Users/lissdx/.kiro/crew-original/scratch/6a48b198/stage-log-cap-check.mjs` exited with 0 and printed `{"cap":500,"mostLines":500,"finalLines":495,"runCount":55,"firstNumber":6,"lastNumber":60,"distinctNumbers":55,"wholeRuns":true,"startCount":60}`, the expected line, character for character, and no warning. Node `v26.0.0` stripped the types of `stage-log-state.ts` and loaded `react` from `src/ui/node_modules/`.

- [x] 9. The project map (design, "`docs/PROJECT_MAP.md`")
  - [x] 9.1 In `docs/PROJECT_MAP.md`, add to the tree `components/stage-log.tsx`, `components/ui/scroll-area.tsx`, `runtime/stage-log-state.ts` and `docs/ui-stages/ui-stage-4-stage-log-on-a-stand-in.md`, each in its place.
    _Requirements: 9.1, 9.4_
    Note, 2026-12-07: the four added: the stage document after `ui-stage-3-chat-on-a-stand-in.md`; `stage-log-state.ts` after `access-level-run-config.ts`; `stage-log.tsx` after `access-level-select.tsx`; `scroll-area.tsx` between `label.tsx` and `select.tsx`.
  - [x] 9.2 Change the rows of `src/ui/`, `src/ui/src/main.tsx`, `App.tsx`, `src/ui/src/query/`, `src/ui/src/runtime/` and `src/ui/src/components/` as the design gives them. No place of a later stage is added.
    _Requirements: 9.2, 9.4_
    Note, 2026-12-07: the five rows changed; no other row and no place of a later stage.
  - [x] 9.3 Quote the changed rows and the head comments of `stage-log-state.ts`, `query-stand-in.ts` and `query-runtime-provider.tsx` (V15).
    _Requirements: 9.2, 9.3_
    Note, 2026-12-07: quoted in the report (12.1).

- [x] 10. The change set and the Python tests
  - [x] 10.1 Record `git -C <repo> status --porcelain`. Expected, besides the entries of 1.2: ` M` for `docs/PROJECT_MAP.md`, `src/ui/vite.config.ts`, `src/ui/src/App.tsx`, `src/ui/src/query/query-contract.ts`, `src/ui/src/query/query-stand-in.ts`, `src/ui/src/runtime/query-runtime-provider.tsx`; `??` for `src/ui/src/components/stage-log.tsx`, `src/ui/src/components/ui/scroll-area.tsx`, `src/ui/src/runtime/stage-log-state.ts`; this spec's own files; no `node_modules/`, `dist/` or `*.tsbuildinfo`. Run `git -C <repo> check-ignore src/ui/node_modules src/ui/dist`, which prints both. When a generated file is not ignored, add its pattern under "# Frontend (src/ui/)" in `.gitignore` and repeat (V13).
    _Requirements: 8.5, 10.1, 10.2, 10.5_
    Note, 2026-12-07: besides the entries of 1.2: ` M` `docs/PROJECT_MAP.md`, `src/ui/src/App.tsx`, `src/ui/src/query/query-contract.ts`, `src/ui/src/query/query-stand-in.ts`, `src/ui/src/runtime/query-runtime-provider.tsx`, `src/ui/vite.config.ts`; `??` `src/ui/src/components/stage-log.tsx`, `src/ui/src/components/ui/scroll-area.tsx`, `src/ui/src/runtime/stage-log-state.ts`; this spec's ` M .spec-state.json` and `?? tasks.md`. No other entry; no `node_modules/`, `dist/` or `*.tsbuildinfo`. `check-ignore` printed `src/ui/node_modules` and `src/ui/dist`. `.gitignore` unchanged.
  - [x] 10.2 Run `uv --directory <repo> run pytest`; it prints the counts of 1.1 (V14).
    _Requirements: 10.4_
    Note, 2026-12-07: `709 passed, 32 deselected in 2.57s`, the counts of 1.1. uv also warned that the shell's `VIRTUAL_ENV` (Kiro Crew's `.venv`) does not match the project's `.venv` and is ignored; the tests ran in the project's environment.

- [x] 11. The dev server and the engineer's browser check (design, V16, V17)
  - [x] 11.1 Start `make -C <repo> dev` as a background task. Its output holds no line naming `vite.config.ts`; `lsof -nP -iTCP:5173 -sTCP:LISTEN` shows `127.0.0.1:5173`; `curl -s http://127.0.0.1:5173/` holds `<title>NovaOps RAG</title>` (V16).
    _Requirements: 8.2, 8.4_
    Note, 2026-12-07: `make dev` started as a background task; its output: `VITE v8.4.1 ready in 332 ms`, `➜ Local: http://127.0.0.1:5173/`, no line naming `vite.config.ts`. `lsof`: `node 12487 … TCP 127.0.0.1:5173 (LISTEN)`. `curl` returned `index.html` with `<title>NovaOps RAG</title>`.
  - [x] 11.2 Stop and ask the engineer to open `http://127.0.0.1:5173` in their own browser and report each of the 14 lines of the design, "The engineer's browser check (V17)", copied into the message as they are. The build uses no browser of its own.
    _Requirements: 11.2_
    Note, 2026-12-07: the 14 lines sent to the engineer as the design gives them; the build used no browser. Waiting for the engineer's report (11.3).
  - [x] 11.3 Record the engineer's words for each line as a note under this task, and claim no line the engineer did not report. Then stop the dev server's background task; `lsof -nP -iTCP:5173 -sTCP:LISTEN` prints nothing.
    _Requirements: 11.2_
    Note, 2026-12-07, the engineer's report, in the engineer's words: "Browser check, 2026-12-07, Chrome, http://127.0.0.1:5173: all 14 lines of the design's browser check (V17) hold." The report covers lines 1 to 14 together; no line was reported apart, and none is claimed beyond that sentence. Then the dev server's background task was stopped; `lsof` on port 5173 printed nothing (exit 1).

- [x] 12. Report
  - [x] 12.1 Report by "Required report" of the Implementation Agent Rules: the change type and scope; one line for each new owner (`runtime/stage-log-state.ts`, `components/stage-log.tsx`, `SAMPLE_RUN` in `query-stand-in.ts`) with its responsibility and its readers; every check of tasks 1 to 11 with its command and observed result, the cap check of 8.2 among them; for each "Done when" item, the check that meets it, by the table of Requirement 11.1; the full absolute path of every file written or changed, each on its own line; that no package was added or removed; the size of `src/ui/node_modules/` before and after; and that nothing was committed.
    _Requirements: 11.1, 11.3, 11.4_
    Note, 2026-12-07: reported to the engineer in the session; `node_modules` `269M` after the build, as before; nothing committed.
  - [x] 12.2 List apart, without changing them: the files untracked before the build (1.2); the chunk-size warning of `make build`; and every mismatch found in `docs/UI_BRIEF.md`, `README.md` or a stage document, with its line and a proposed wording: at least `docs/UI_BRIEF.md`, section 9 ("UI stage 4 is next").
    _Requirements: 9.5, 10.5, 11.4_
    Note, 2026-12-07: reported to the engineer in the session, unchanged: `docs/UI_BRIEF.md` line 129 (section 9), with a proposed wording; `README.md` names no UI stage and has no mismatch.
