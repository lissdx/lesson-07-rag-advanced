# Design: UI stage 4, Stage log on a stand-in

## Overview

The page gets the stage log: a band below the chat, headed "Stage log", with one row per step of the query pipeline as the run reports it. The stand-in plays one sample run per question: it reports a line that marks the run as a demonstration, then the six steps of a default run, each after a wait as long as its sample duration, then returns the sample answer of UI stage 3. The runtime module's `ChatModelAdapter` starts the run, passes each report to the log's state, and returns the answer as one message, so the Thread's running indicator stays until the answer arrives, as in UI stage 3. The runtime keeps owning the messages; the log's state holds the steps of one run and is apart from them.

```text
App.tsx ── heading "NovaOps RAG"
   └── QueryRuntimeProvider (runtime/query-runtime-provider.tsx)
         stageLog, stageLogDispatch = useReducer(stageLogReducer)   (runtime/stage-log-state.ts)
         useLocalRuntime(adapter) ── owns the messages
         │   adapter.run({ messages, runConfig })
         │     stageLogDispatch(run-started)                        the log is emptied
         │     answer = await answerQuery(request, report =>        (query/query-stand-in.ts, the only importer)
         │                stageLogDispatch(run-reported, report))
         │         stand-in: note ─ wait 0.4 s ─ step query-embedding ─ wait 0.3 s ─ step subject-planning
         │                   ─ … ─ wait 0.3 s ─ step citation ─ answer
         │     → content: [text, source(document) …]                one message, as in UI stage 3
         ├── Thread (unchanged): messages, the indicator ● while the run lasts, then the answer
         └── StageLogContext value = stageLog
               └── StageLog (components/stage-log.tsx): "Stage log", the note, the rows in a ScrollArea
```

In UI stage 5, the server's HTTP/SSE stream takes the stand-in's place; the chat's and the log's presentation components do not change; existing modules are extended rather than rewritten wherever that is possible (Requirement 5.7).

## How the approved requirements are read

1. **"A run that carries no such line shows none" (decision `demo-marking` A, 3.6).** The line is a report of the run, of the kind `note`. The log shows the note it was given and nothing when it was given none.
2. **"The stand-in SHALL be the only module of ours that waits" (5.3).** The stand-in's waits are the only timers of a run. The supplied hook `hooks/use-copy-to-clipboard.ts` (line 44) starts a `setTimeout` for the copy button's "copied" state; it is supplied code, not ours to change, and plays no part in a run.
3. **"No clock" (3.3).** A timer paces the reports; no time value goes into the sample, and the durations shown are the sample's, not measured.
4. **The step names and one owner (3.7).** The names belong to the Python handlers (`super().__init__(name=…)`); the frontend cannot read them before the server exists. The sample run writes them once, as demonstration data, and the check V11 compares them with the handlers. The same holds for the access levels in UI stage 3.
5. **"Scrolled into view in the log" (1.7).** The newest row is brought into view inside the log's scroll area. The message list does not move, because the row is not inside it.
6. **Keyboard (non-functional requirement 4).** The browser check gets one line for it beside the lines that Requirement 11.2 lists.

## Research findings

Read on 2026-12-07. One read of a public registry: the shadcn/ui item `scroll-area` of the style `radix-nova`, through the installed CLI (`src/ui/node_modules/.bin/shadcn view scroll-area -c src/ui`). Everything else from the repository and the installed packages in `src/ui/node_modules/`: `@assistant-ui/react` `0.15.38`, `@assistant-ui/core` `0.3.38`, `radix-ui` `1.8.3` with `@radix-ui/react-scroll-area` `1.4.2`, `lucide-react` `1.88.0`, `react` `19.3.1`, `vite` `8.4.1`, `@types/node` `26.6.11`. The assistant-ui documentation is cited from the research of UI stage 3 (its design, F1 and F3), not read again.

### F1. The steps of the pipeline (Requirements 3.1, 3.2)

`src/rag_advanced/query/main.py`, `create_query_pipeline`, lines 239 to 257:

```python
pipeline = Pipeline(PIPELINE_NAME).add_feeder(question_feeder)
if query_defaults.rewriting:
    pipeline = pipeline.add_processor(
        QueryRewritingProcessorHandler(query_defaults, query_strategies.query_rewriting)
    )
return (
    pipeline.add_processor(QueryEmbeddingProcessorHandler(query_strategies.query_embedding))
    .add_processor(
        SubjectPlanningProcessorHandler(
            ...
        )
    )
    .add_processor(RetrievalProcessorHandler(query_defaults, query_strategies.retrieval))
    .add_processor(RerankingProcessorHandler(query_defaults, query_strategies.reranking))
    .add_processor(AnsweringProcessorHandler(query_strategies.answering))
    .add_processor(CitationProcessorHandler())
    .add_collector(cited_answer_collector)
)
```

`settings.toml`, line 50: `rewriting = false`. The names, from each handler's constructor under `src/rag_advanced/query/query_pipeline/processors/`:

| Step | Line |
| --- | --- |
| `query-embedding` | `query_embedding/query_embedding_processor_handler.py:19`: `super().__init__(name="query-embedding", description="gives each search query its vector")` |
| `subject-planning` | `planning/subject_planning_processor_handler.py:44`: `super().__init__(name="subject-planning", description="picks the subjects of each search query by its vector")` |
| `retrieval` | `retrieval/retrieval_processor_handler.py:31`: `super().__init__(name="retrieval", description="finds the candidates of each search query")` |
| `reranking` | `reranking/reranking_processor_handler.py:19`: `super().__init__(name="reranking", description="keeps the candidates that best answer the original question")` |
| `answering` | `answering/answering_processor_handler.py:14`: `super().__init__(name="answering", description="answers the original question from the kept chunks")` |
| `citation` | `citation/citation_processor_handler.py:19`: `super().__init__(name="citation", description="sorts the names the answer cites into sources and unknown")` |

`query-rewriting` (`rewriting/query_rewriting_processor_handler.py:16`) is left out by decision `sample-steps` A.

### F2. How a run reports its steps (Requirements 4, 5.1 to 5.4)

- **The adapter.** `ChatModelAdapter = { run(options): Promise<ChatModelRunResult> | AsyncGenerator<ChatModelRunResult, void> }` (`@assistant-ui/core/dist/runtime/utils/chat-model-adapter.d.ts`, line 42). With a `Promise`, the runtime gets one result when `run` resolves; until then the assistant message runs and the Thread draws its indicator. UI stage 3 uses this, and its acceptance confirmed the indicator, then the whole answer.
- **What carries progress inside the runtime, and why it is not used.** `ChatModelRunResult.metadata` has `custom`, `unstable_data` and `steps` (lines 12 to 22), and the generator form yields "the full cumulative content on each iteration" (UI stage 3, F3). Both put the progress into the assistant message: the first breaks Requirement 5.2 (the messages hold no step); the second shows content before the answer, which 4.4 forbids.
- **What the design uses.** `run` stays one `async` function that returns one result. Inside it, before the answer, the adapter passes each report of the run to the log's state. `run` is our function (the LocalRuntime documentation: "A `ChatModelAdapter.run` function", UI stage 3, F1), so calling our own state from it uses no internal API of assistant-ui.
- **The adapter across renders.** `useLocalRuntime` reads its adapter on every render and passes it to the thread with `__internal_setOptions` in a layout effect (`@assistant-ui/core/dist/react/runtimes/useLocalRuntime.js`, lines 39 to 49 and 115 to 123). An adapter created once per provider with `useMemo` stays the same object, whatever re-renders the provider.
- **React for the log's state.** `useReducer` gives a `dispatch` that keeps its identity across renders, so the adapter can hold it; React 19 renders a context as its own provider (`<StageLogContext value={…}>`) and reads it with `use`. `useSyncExternalStore` reads a store of ours with `subscribe` and `getSnapshot`. Both are React's documented ways; decision `log-state-owner` chooses.

### F3. The established component of the log (Requirements 1.5, 1.6, 1.10, 2.1)

- **shadcn/ui `scroll-area`, style `radix-nova`** (the registry item, read through the CLI): one file, `registry/radix-nova/ui/scroll-area.tsx`, which the CLI writes as `src/ui/src/components/ui/scroll-area.tsx` by the aliases of `components.json`. Its dependency is `cn`, already in `package.json` at `0.5.2`; it imports `ScrollArea` from `radix-ui`, already installed, which holds `@radix-ui/react-scroll-area` `1.4.2`. It exports `ScrollArea`, a Radix root with a viewport (`size-full`, a focus ring `focus-visible:ring-ring/50`) and a vertical `ScrollBar` whose thumb is `bg-border`. Its colours are `--border` and `--ring`, which the theme file defines (`intellij-light-theme.css`, lines 27 and 29) and `index.css` maps (lines 9 and 11). It holds no colour class of Tailwind's palette.
- **assistant-ui's step displays** (`reasoning`, `tool-group`, the chain of thought) draw parts of an assistant message. The log is outside the messages (5.2), and UI stage 3 removed them; none fits.
- **The completion icon.** `lucide-react` `1.88.0` exports `CircleCheck` (`dist/lucide-react.d.ts`, line 5866).
- **Keyboard.** The rows hold no focusable element. Current Chrome and Firefox let Tab reach a scroll container whose content holds none, and the arrow keys then scroll it; the scroll area's viewport draws a focus ring for it. The browser check confirms it (line 7 of V16).

### F4. The warning of `vite.config.ts` (Requirement 8.4)

- `make build` prints, as UI stage 2 recorded (task 4.5's note): "Your Vite config uses features that are unsupported by `configLoader: 'native'`, which is planned to become the default in a future major version of Vite: `__dirname` (vite.config.ts:11:25). Use `import.meta.dirname` instead".
- `vite.config.ts`, line 11: `'@': path.resolve(__dirname, './src'),`. `import.meta.dirname` is the directory of the module, the value `__dirname` gives a CommonJS module. `@types/node` `26.6.11` declares it (`web-globals/importmeta.d.ts`, line 7: `dirname: string;`), and `tsconfig.node.json`, which type-checks `vite.config.ts`, has `"types": ["node"]`. The README asks for Node.js 22.13 or later, which has it.

### F5. The HTTP/SSE stream of UI stage 5 (Requirement 5.7)

The run of this stage is one call with three parts: the request in, the reports of the run passed to a listener as they come, the answer returned at the end. A server's stream that sends a report for each step and then the answer gives the same three parts to the same adapter. The log reads only its state, and the Thread and the selector read only the runtime. The result for UI stage 5 is that of Requirement 5.7; this design lists no file for it.

### F6. The versions (Requirement 7)

No new package. The shadcn/ui CLI is the project's own `shadcn` dependency, `4.24.1`, run from `src/ui/node_modules/.bin/shadcn`, as in UI stage 3. `.npmrc` keeps `save-exact=true`.

## Decisions

### Answered with the requirements

- `sample-steps` A: the six processors of a default run (F1).
- `demo-marking` A: the run carries the line; the log shows what the run reports.
- `step-pacing` A: each step's wait is its sample duration.
- Carried over from UI stage 3: `docs-place` A (the rows of `docs/PROJECT_MAP.md` and head comments) and `browser-check` A (the engineer's own browser).

### Open: `log-state-owner`, the owner of the log's state (Requirement 5.4)

Options:

- **A (recommended):** React state of `QueryRuntimeProvider`. A module of ours, `runtime/stage-log-state.ts`, holds the type of the log's state, its reducer, its context and the hook `useStageLog()`. The provider keeps the state with `useReducer`, creates the adapter once with the reducer's `dispatch`, and gives the state to the context; the log's component reads it with `useStageLog()`. The state lives and ends with the provider, beside the runtime, and the module holds no subscription code.
- **B:** an object of ours, `StageLogStore`, with `subscribe` and `getSnapshot`, created once per provider and given to the adapter and, through a context, to the log's component, which reads it with `useSyncExternalStore`. It holds the list of listeners itself.
- **C:** one `StageLogStore` at module level, imported by the runtime module and by the log's component; no context. The least code; the state lives as long as the module, not the provider.

The files below follow A.

### Open: `sample-run-form`, the form of the sample run's record (Requirements 3.7, 3.8)

Options:

- **A:** a module of its own, `query/query-sample-run.ts`: one typed constant, `SAMPLE_RUN` (the note, the six steps with their durations, the answer's body and sources), and the function of the answer's first line. `query-stand-in.ts` keeps only the playing: the waits and the reports.
- **B (recommended):** the same constant and function in `query-stand-in.ts`, declared apart from `answerQuery`, which plays them. No new module: the stand-in already holds the sample body and sources (UI stage 3), and the record is one constant that UI stage 5 can read on its own.
- **C:** a JSON file, `query/query-sample-run.json`, data only and readable from any language. The answer's first line becomes a template with two placeholders, which the stand-in fills; the stand-in checks the record against its type when the page is built.

The files below follow B.

### Settled in this design

- **The run's boundary (F2, F5).** `answerQuery(request, runReportListener)` reports through the listener and returns the answer; one call per question (5.1).
- **The note's wording (3.6):** "Demonstration run: the steps and their durations are a sample; no pipeline ran." It names no place.
- **The durations (3.4):** `query-embedding` 400 ms, `subject-planning` 300 ms, `retrieval` 500 ms, `reranking` 900 ms, `answering` 1400 ms, `citation` 300 ms; 3.8 seconds in all. The note is reported at once, and the answer right after the last step, with no wait of its own.
- **The format of a duration (1.3):** seconds with one decimal and a space, `0.4 s`, as in the sketch of `docs/UI_BRIEF.md`, section 4.1.
- **The height (1.5):** one third of the page's height, `h-1/3`, at least 8 rem (`min-h-32`). At a window of 900 pixels the six rows fit; at about 600 pixels they do not, and the log scrolls.
- **The component (1.10):** shadcn/ui `scroll-area` (F3) and Lucide's `CircleCheck`.
- **`vite.config.ts` (8.4):** `__dirname` becomes `import.meta.dirname` (F4); nothing else changes.

## The files

### What `shadcn add` writes

The build runs `src/ui/node_modules/.bin/shadcn add scroll-area` with `-c` naming `src/ui` and `--yes`. Expected: one new file, `src/ui/src/components/ui/scroll-area.tsx`, the registry's text with `cn` imported from `@/lib/utils` (as in `components/ui/badge.tsx`). It stays as supplied: `StageLog` imports `ScrollArea`, and `ScrollArea` uses `ScrollBar`. `package.json`, `package-lock.json`, `components.json` and `index.css` do not change.

### `query/query-contract.ts` (changed)

Added after `QueryAnswer`; the rest stays:

```ts
/** One step of a run, reported when it ends. */
export type QueryStep = {
  /** The name of the pipeline's processor, as its handler gives it to yapypl. */
  readonly name: string
  /** How long the step took, in milliseconds. */
  readonly durationMs: number
}

/** What a run reports before its answer: a note on the run, or a step that has ended. */
export type QueryRunReport =
  | { readonly kind: 'note'; readonly text: string }
  | { readonly kind: 'step'; readonly step: QueryStep }

/** Receives each report of a run, in the order of the run. */
export type QueryRunReportListener = (report: QueryRunReport) => void
```

The head comment gains: "A run reports a note and its steps to a listener, then returns the answer."

### `query/query-stand-in.ts` (changed; decision `sample-run-form` B)

```ts
/**
 * The stand-in: plays the sample run of a query in the browser, with no
 * backend, no network and no model. It reports the run's note, then each
 * step after a wait as long as the step's sample duration, then returns the
 * sample cited answer. SAMPLE_RUN is the one record of the sample run; UI
 * stage 5 reproduces it. Only runtime/query-runtime-provider.tsx imports
 * this module. From UI stage 5, the server's HTTP/SSE stream takes its place.
 */
import type { QueryAnswer, QueryRequest, QueryRunReportListener, QueryStep } from './query-contract'

/** The sample run: its note, its steps with their durations, and the answer's fixed body and sources. */
const SAMPLE_RUN = {
  note: 'Demonstration run: the steps and their durations are a sample; no pipeline ran.',
  steps: [
    { name: 'query-embedding', durationMs: 400 },
    { name: 'subject-planning', durationMs: 300 },
    { name: 'retrieval', durationMs: 500 },
    { name: 'reranking', durationMs: 900 },
    { name: 'answering', durationMs: 1400 },
    { name: 'citation', durationMs: 300 },
  ],
  answerBody: [
    'A real answer states each fact with the document it came from, as this sample does.',
    '',
    '**Severance** follows a formula [handbook/severance.md]:',
    '',
    '- 4 weeks of base pay [handbook/severance.md];',
    '- 2 more weeks for each completed year of service [handbook/severance.md];',
    '- at most 16 weeks in total [handbook/severance.md].',
    '',
    'How a promotion is decided is described in the career guide [handbook/making-a-career.md].',
  ].join('\n'),
  answerSources: ['handbook/severance.md', 'handbook/making-a-career.md'],
} as const satisfies {
  readonly note: string
  readonly steps: readonly QueryStep[]
  readonly answerBody: string
  readonly answerSources: readonly string[]
}

export async function answerQuery(
  request: QueryRequest,
  runReportListener: QueryRunReportListener,
): Promise<QueryAnswer> {
  runReportListener({ kind: 'note', text: SAMPLE_RUN.note })
  for (const step of SAMPLE_RUN.steps) {
    await waitFor(step.durationMs)
    runReportListener({ kind: 'step', step })
  }
  return { text: `${demonstrationLine(request)}\n\n${SAMPLE_RUN.answerBody}`, sources: SAMPLE_RUN.answerSources }
}

function waitFor(durationMs: number): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, durationMs))
}
```

`demonstrationLine` and `literalMarkdown` stay as they are. `STAND_IN_WAIT_MS`, `SAMPLE_SOURCES` and `SAMPLE_BODY` go; their values move into `SAMPLE_RUN` unchanged (Requirement 3.5).

### `runtime/stage-log-state.ts` (new; decision `log-state-owner` A)

```ts
/**
 * The state of the stage log: the note and the steps of one run, held apart
 * from the chat's messages. QueryRuntimeProvider owns it with useReducer: its
 * chat model adapter dispatches run-started when a question is submitted,
 * then each report of the run. The stage log reads it with useStageLog().
 * From UI stage 5, the reports come from the server's stream; this state
 * does not change.
 */
import { createContext, use } from 'react'
import type { QueryRunReport, QueryStep } from '@/query/query-contract'

export type StageLog = {
  /** The run's note, or null when the run gave none. */
  readonly note: string | null
  /** The steps of the run, in the order they were reported. */
  readonly steps: readonly QueryStep[]
}

export type StageLogAction =
  | { readonly kind: 'run-started' }
  | { readonly kind: 'run-reported'; readonly report: QueryRunReport }

export const EMPTY_STAGE_LOG: StageLog = { note: null, steps: [] }

export function stageLogReducer(stageLog: StageLog, action: StageLogAction): StageLog {
  if (action.kind === 'run-started') return EMPTY_STAGE_LOG
  const { report } = action
  return report.kind === 'note'
    ? { ...stageLog, note: report.text }
    : { ...stageLog, steps: [...stageLog.steps, report.step] }
}

export const StageLogContext = createContext<StageLog>(EMPTY_STAGE_LOG)

/** The stage log of the current run, or of the last one between runs. */
export function useStageLog(): StageLog {
  return use(StageLogContext)
}
```

### `runtime/query-runtime-provider.tsx` (changed; the runtime module)

```tsx
/**
 * The runtime of the chat: assistant-ui's LocalRuntime, which owns the
 * messages, and the state of the stage log, which holds the steps of one run
 * apart from them. Its chat model adapter empties the stage log, passes the
 * newest question and the access level of its run configuration
 * (RunConfig.custom.accessLevel, set by the access-level selector) to the
 * stand-in with a listener that passes each report of the run to the stage
 * log, and returns the answer as one message: the text, then one document
 * source per cited file.
 * From UI stage 5, the server's HTTP/SSE stream takes the stand-in's place;
 * the chat's and the stage log's components do not change.
 */
import { useMemo, useReducer, type Dispatch, type ReactNode } from 'react'
// … the imports of UI stage 3 …
import { EMPTY_STAGE_LOG, StageLogContext, stageLogReducer, type StageLogAction } from './stage-log-state'

function createQueryChatModelAdapter(stageLogDispatch: Dispatch<StageLogAction>): ChatModelAdapter {
  return {
    async run({ messages, runConfig }) {
      stageLogDispatch({ kind: 'run-started' })
      const answer = await answerQuery(
        { question: newestQuestion(messages), accessLevel: accessLevelOfRunConfig(runConfig) },
        (report) => stageLogDispatch({ kind: 'run-reported', report }),
      )
      return { content: answerParts(answer) }
    },
  }
}

export function QueryRuntimeProvider({ children }: { readonly children: ReactNode }) {
  const [stageLog, stageLogDispatch] = useReducer(stageLogReducer, EMPTY_STAGE_LOG)
  const chatModelAdapter = useMemo(() => createQueryChatModelAdapter(stageLogDispatch), [stageLogDispatch])
  const runtime = useLocalRuntime(chatModelAdapter)
  return (
    <AssistantRuntimeProvider runtime={runtime}>
      <StageLogContext value={stageLog}>{children}</StageLogContext>
    </AssistantRuntimeProvider>
  )
}
```

`newestQuestion` and `answerParts` stay as they are; the module constant `queryChatModelAdapter` is replaced by `createQueryChatModelAdapter`. The answer's parts are text and document sources only, as in UI stage 3 (5.2).

### `components/stage-log.tsx` (new)

```tsx
import { useEffect, useId, useRef } from 'react'
import { CircleCheck } from 'lucide-react'
import { ScrollArea } from '@/components/ui/scroll-area'
import { useStageLog } from '@/runtime/stage-log-state'

/** The stage log: the run's note and one row per reported step, below the chat. */
export function StageLog() {
  const { note, steps } = useStageLog()
  const headingId = useId()
  const newestRowRef = useRef<HTMLLIElement>(null)

  useEffect(() => {
    newestRowRef.current?.scrollIntoView({ block: 'nearest' })
  }, [steps.length])

  return (
    <section
      aria-labelledby={headingId}
      className="border-border bg-background flex h-1/3 min-h-32 shrink-0 flex-col border-t"
    >
      <h2 id={headingId} className="text-foreground px-4 pt-2 text-sm font-semibold">
        Stage log
      </h2>
      {note === null ? null : <p className="text-muted-foreground px-4 text-xs">{note}</p>}
      <ScrollArea className="min-h-0 flex-1">
        <ol className="flex flex-col gap-1 px-4 py-2 text-sm">
          {steps.map((step, index) => (
            <li
              key={index}
              ref={index === steps.length - 1 ? newestRowRef : undefined}
              className="flex items-center gap-2"
            >
              <CircleCheck aria-hidden="true" className="text-primary size-4 shrink-0" />
              <span className="sr-only">completed:</span>
              <span className="text-foreground font-mono">{step.name}</span>
              <span className="text-muted-foreground ms-auto tabular-nums">{durationText(step.durationMs)}</span>
            </li>
          ))}
        </ol>
      </ScrollArea>
    </section>
  )
}

/** A duration in seconds with one decimal: 400 → "0.4 s". */
function durationText(durationMs: number): string {
  return `${(durationMs / 1000).toFixed(1)} s`
}
```

It holds no sample value, no text about samples and no timer (5.3). Its colours are the theme's: `border`, `background`, `foreground`, `muted-foreground`, `primary`.

### `App.tsx` (changed)

`StageLog` is added after the Thread's box, inside `main`:

```tsx
<main className="flex h-svh flex-col">
  <h1 className="border-border text-foreground border-b px-4 py-3 text-lg font-semibold">NovaOps RAG</h1>
  <div className="min-h-0 flex-1">
    <Thread components={THREAD_COMPONENTS} />
  </div>
  <StageLog />
</main>
```

### `vite.config.ts` (changed)

Line 11 only: `'@': path.resolve(import.meta.dirname, './src'),` (F4).

### `docs/PROJECT_MAP.md` (decision `docs-place` A, carried over)

- **The tree:** `components/stage-log.tsx`, `components/ui/scroll-area.tsx`, `runtime/stage-log-state.ts`, and `docs/ui-stages/ui-stage-4-stage-log-on-a-stand-in.md`.
- **The rows:** `src/ui/` names the stage log ("the chat on a stand-in with the stage log below it: … the steps of the sample run one by one, then a sample cited answer"); `main.tsx`, `App.tsx` ("the heading, the chat and the stage log"); `src/ui/src/query/` (the step and run-report types of the contract; the stand-in plays `SAMPLE_RUN`, the note and six steps of a default run with their waits, then the answer); `src/ui/src/runtime/` (`stage-log-state.ts`, the state of the stage log, owned by the provider; the adapter empties it and passes each report of the run to it); `src/ui/src/components/` (`stage-log.tsx`, the stage log; `ui/scroll-area`).
- Nothing of a later stage (9.4).

## The order of the build

1. Record the starting point: `uv run pytest` counts; `git status --porcelain` (the files outside this stage); the SHA-256 of the theme file, `index.css`, `components.json`, `package.json` and `package-lock.json`; the output of `make build`, with its two warnings.
2. Change `vite.config.ts` (F4); `make build` prints no warning about `vite.config.ts`.
3. Run `shadcn add scroll-area` ("What `shadcn add` writes"); record its output and the new files.
4. Extend the contract; rewrite the stand-in's sample into `SAMPLE_RUN` and give `answerQuery` its listener.
5. Add `runtime/stage-log-state.ts`; change the runtime module.
6. Add `components/stage-log.tsx`; change `App.tsx`.
7. `make build`, `npm ls --all`, and the searches of the verification plan.
8. Update `docs/PROJECT_MAP.md`.
9. The change set and `uv run pytest`.
10. `make dev`; the address and the title; the engineer's browser check.
11. The report.

## Verification plan

| Id | Check | Expected | Requirements |
| --- | --- | --- | --- |
| V1 | `make build` | exit 0; no line naming `vite.config.ts`; the chunk-size warning recorded, not fixed | 7.1, 8.3, 8.4 |
| V2 | `npm ls --all` in `src/ui/`; the SHA-256 of `package.json` and `package-lock.json` | exit 0; both unchanged | 7.1 to 7.5 |
| V3 | the output and new files of `shadcn add scroll-area` | `components/ui/scroll-area.tsx` only; `components.json` and `index.css` unchanged | 1.10, 2.1 |
| V4 | the SHA-256 of the theme file | unchanged | 2.1 |
| V5 | a search of `src/ui/src/` without the theme file for `#[0-9a-fA-F]{3,8}\b`, `rgb(`, `hsl(`, `oklch(` and colour names; of the new and changed modules for the colour classes of Tailwind's palette; for `dark` | none in the modules of this stage; only what UI stage 3 recorded in supplied code | 2.2, 2.3 |
| V6 | a search of `src/ui/src/` for `fetch(`, `XMLHttpRequest`, `WebSocket`, `EventSource`, `sendBeacon`, `http://`, `https://` | none | 3.9 |
| V7 | a search of `src/ui/src/` for `localStorage`, `sessionStorage`, `indexedDB`, `document.cookie` | none | 4.8 |
| V8 | a search of `src/ui/src/` for imports of `query-stand-in` and of `createQueryChatModelAdapter` | `runtime/query-runtime-provider.tsx` only | 5.5 |
| V9 | a search of `components/stage-log.tsx` and `runtime/stage-log-state.ts` for `setTimeout`, `setInterval`, `requestAnimationFrame`; of `src/ui/src/` for the three | none in the two; in `src/ui/src/`, `query/query-stand-in.ts` and the supplied `hooks/use-copy-to-clipboard.ts` only | 5.3 |
| V10 | the runtime module quoted | one `answerQuery` call in `run`; `run-started` before it; the content parts text and `source` only | 5.1, 5.2, 4.1 |
| V11 | `SAMPLE_RUN.steps` against F1 | the six names in F1's order; each duration at least 300 ms; their sum 3,800 ms, between 2 and 5 seconds | 3.1 to 3.4 |
| V12 | `SAMPLE_RUN.answerBody` and `answerSources` against UI stage 3's `SAMPLE_BODY` and `SAMPLE_SOURCES` (`git show 5b9e67a:src/ui/src/query/query-stand-in.ts`) | equal | 3.5 |
| V13 | `git status --porcelain`; `git check-ignore src/ui/node_modules src/ui/dist` | the change set of Requirement 10.1 and the files of step 1, apart; no generated file | 8.5, 10.1, 10.2, 10.5 |
| V14 | `uv run pytest` | the counts of step 1 | 10.4 |
| V15 | `docs/PROJECT_MAP.md` and the head comments of `stage-log-state.ts`, `query-stand-in.ts` and `query-runtime-provider.tsx` quoted | as "The files" give them | 9 |
| V16 | `make dev` in the background: its output; `lsof -nP -iTCP:5173 -sTCP:LISTEN`; `curl -s http://127.0.0.1:5173/` | no line naming `vite.config.ts`; `127.0.0.1:5173`; `<title>NovaOps RAG</title>` | 8.2, 8.4 |
| V17 | the engineer's browser check, below | each line as the engineer reports it | 11.2 |

### The engineer's browser check (V17)

The build sends these lines as they are and records the engineer's words for each.

1. The page shows the heading "NovaOps RAG", the chat with the composer, and below the composer a band headed "Stage log" with no row, in the theme's light grey and blue (Done when 2; 1.8).
2. A question sent with Enter appears in the chat, and the running indicator stays in the answer's place while the rows appear (Done when 3, 4).
3. Above the rows, the line "Demonstration run: the steps and their durations are a sample; no pipeline ran." (3.6).
4. The rows appear one after another, not at once: `query-embedding` 0.4 s, `subject-planning` 0.3 s, `retrieval` 0.5 s, `reranking` 0.9 s, `answering` 1.4 s, `citation` 0.3 s, each with a check icon (Done when 5, 6, 7).
5. The answer appears whole after the `citation` row, with its sources list; the rows and the line stay (Done when 8, 10).
6. With the window about 600 pixels high, so that the rows do not fit: each new row comes into view as it appears; the wheel over the log scrolls the log and the message list does not move, and the wheel over the messages scrolls them and the log does not move (Done when 9; 1.7).
7. Tab reaches the log, which shows a focus ring, and the arrow keys scroll it (non-functional requirement 4).
8. A second question empties the log before its first row appears (Done when 11).
9. Three questions, with both access levels: each is answered once, in order, and stays; during a run, the send button and Enter do nothing (Done when 12).
10. With the access level changed during a run: that answer names the level it was sent with, and its rows are the same six (4.7).
11. A reload empties the conversation and the log (Done when 13).
12. The network panel shows every request going to `127.0.0.1:5173` (Done when 15).
13. The console shows no error.

## Error handling: where the build stops

The build stops, reports and waits for the engineer when:

1. `shadcn add scroll-area` fails, asks a question with no terminal to answer it, writes a file other than `components/ui/scroll-area.tsx`, or changes `package.json`, `package-lock.json`, `components.json` or `index.css`.
2. `make build` fails, or still prints a warning naming `vite.config.ts` after step 2.
3. The scroll area uses a CSS variable that the theme file does not define (2.1).
4. A search of the verification plan finds what it must not, and the cause lies outside this stage's files.
5. `uv run pytest` gives other counts than step 1.
6. The engineer reports a line of V17 as failed; the build reports the line and its cause and changes nothing until the engineer decides.

The stand-in has no failure path; a refused or failed run is UI stage 5's (3.10).

## Cost

No model call and no paid service. `shadcn add` reads the public registry of shadcn/ui at no charge, and no package is installed. The size of `src/ui/node_modules/` before and after is reported.
