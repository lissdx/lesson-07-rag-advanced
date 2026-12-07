# Design: UI stage 3, Chat on a stand-in

## Overview

The page gets the chat: assistant-ui's Thread from its registry, trimmed to the stage's chat, with an access-level selector in the composer and a sources list below each answer. The messages live in assistant-ui's `LocalRuntime`. Its `ChatModelAdapter` takes the newest question and the access level that travels with it in the run configuration, passes them to the stand-in, and returns the stand-in's answer as one message: the text, then one document source per cited file. The stand-in waits 1.5 seconds, so the Thread's running indicator shows, then returns one fixed sample cited answer whose first line names the access level and repeats the question.

```text
App.tsx ── heading "NovaOps RAG"
   └── QueryRuntimeProvider (runtime/query-runtime-provider.tsx)
         useLocalRuntime(queryChatModelAdapter) ── owns the messages
         │      run({ messages, runConfig })
         │        question     = newest user message
         │        accessLevel  = accessLevelOfRunConfig(runConfig)   (runtime/access-level-run-config.ts)
         │        answerQuery({ question, accessLevel })             (query/query-stand-in.ts, the only importer)
         │        → content: [text, source(document) …]
         └── Thread (components/assistant-ui/elements/thread.aui.tsx, trimmed)
               ├── messages: user text; assistant: indicator ● while running, then
               │   MarkdownText + "Sources" list of the source parts (Sources badges)
               └── composer: input, send button, ComposerExtra = AccessLevelSelect
                     AccessLevelSelect writes runConfig { custom: { accessLevel } }
```

In UI stage 5, the server's HTTP/SSE answer takes the stand-in's place, the chat presentation components do not change, and existing modules are extended rather than rewritten wherever that is possible (Requirement 7.4).

## How the approved requirements are read

1. **"The first line" with a question of several lines (8.1, 8.2).** The first line repeats the question with its line breaks shown as spaces, as Markdown itself shows a single line break; every other character reads as typed.
2. **`App.tsx` and the runtime module (7.3).** `App.tsx` wraps the chat in `QueryRuntimeProvider`; it imports neither the stand-in nor the adapter, which stay inside the runtime module. The Thread and the selector do not import the runtime module.
3. **Decision `thread-extras` A, "no function here".** It covers the displays that have no function on this page as well as the controls: the history skeleton (no history adapter), the voice-conversation messages (no voice adapter), and the reasoning, tool-call, file, image and data displays (the stand-in returns text and sources only). Requirement 1.5 then removes their files.
4. **What stays, besides the copy action and scroll to bottom.** The welcome text "How can I help you today?", which is not a suggestion; the error display of a message, which is a display and not a control, without its Resume and Refresh buttons (1.4: regenerate or refresh); the copy button of a code block in the Markdown text, which belongs to the copy action and appears only on a code block, which the sample does not hold.
5. **"Colour name" (2.2).** The CSS keyword `transparent`, in the Thread's `--composer-bg`, holds no colour value and is not a colour name in the sense of 2.2.
6. **"No URL that the page requests" (6.2).** As in UI stage 2: `components.json`, a configuration file read by the shadcn/ui CLI, is not a page source.
7. **"Exactly two values, shown as written" (3.1).** The select shows `employee` or `manager` in its trigger and lists both in its menu.

## Research findings

Read on 2026-12-07. Within the standing allowance of three web reads: (1) the registry items of assistant-ui, eleven JSON files in one request; (2) `https://www.assistant-ui.com/docs/runtimes/pick-a-runtime.md`; (3) `https://www.assistant-ui.com/docs/runtimes/custom/local-runtime.md`. Four version lookups on the npm registry (`npm view`). Everything else from the installed packages, `@assistant-ui/react` `0.15.38` and `@assistant-ui/core` `0.3.38`, in `src/ui/node_modules/`. Not read: `examples/with-react-router` of the assistant-ui repository (F3).

### F1. The runtime

- **The official guide**, "Your own backend" of `pick-a-runtime.md`:

  | Runtime | Needs | When |
  | --- | --- | --- |
  | `LocalRuntime` | "A `ChatModelAdapter.run` function" | "You have a `fetch` call to make and want assistant-ui to keep the state" |
  | `ExternalStoreRuntime` | "Your messages and a handler per action" | "Your messages already live in Redux, Zustand, TanStack Query or similar" |
  | `AssistantTransport` | "A backend that streams its agent state" | "Your agent has state worth showing, or you need commands of your own" |

  Its decision tree ends: "no, it speaks another protocol → LocalRuntime, with a ChatModelAdapter that calls it".
- **`LocalRuntime` keeps the messages** (Requirement 1.3); `ExternalStoreRuntime` reads them from the application's store, which 1.3 rules out. `AssistantTransport` is built on `ExternalStoreRuntime` and a protocol of assistant-ui's, not our event format (`docs/UI_BRIEF.md`, section 6: "The event format has one owner, the server's schemas").
- **`useLocalRuntime(chatModel, options?)`** returns an `AssistantRuntime` (`@assistant-ui/core/dist/react/runtimes/useLocalRuntime.d.ts`). `ChatModelAdapter = { run(options): Promise<ChatModelRunResult> | AsyncGenerator<ChatModelRunResult, void> }`; `ChatModelRunOptions` holds `messages`, `runConfig`, `abortSignal` and `context` (`runtime/utils/chat-model-adapter.d.ts`).
- **What a local runtime turns on** (`runtimes/local/local-thread-runtime-core.js`, lines 108 to 124): `switchToBranch`, `edit`, `reload`, `cancel` and `unstable_copy` are `true`; `speech`, `dictation`, `voice`, `attachments`, `feedback` and `queue` are `false`. So the supplied Thread's edit, reload, branch and stop controls work on this page unless removed (decision `thread-extras`).

### F2. The access level with a run

- **`RunConfig = { readonly custom?: Record<string, unknown> }`** (`types/message.d.ts`). The LocalRuntime documentation, "API reference": "`runConfig`: `RunConfig` — Run configuration with optional custom metadata."
- **The composer holds it:** `setRunConfig(runConfig: RunConfig): void` on the composer of the store (`store/scopes/composer.d.ts`, line 83), the API that components reach through `useAui()`; its state carries `runConfig`, read with `useAuiState`.
- **It is captured when the question is sent:** `send()` puts `runConfig: this.runConfig` into the message it dispatches (`runtime/base/base-composer-runtime-core.js`, lines 227 to 230 and 295), the local runtime starts the run with `runConfig: message.runConfig ?? {}` (`local-thread-runtime-core.js`, line 640), and the run passes it to the adapter. `send()` empties the text but keeps the run configuration; only `reset()` clears it (line 200). So a change of the selector during a run does not reach that run (Requirement 3.5), and the choice stays for the next question (3.2).

### F3. The HTTP/SSE answer of UI stage 5 (Requirement 7.4)

- The LocalRuntime documentation shows `run` calling `fetch(…, { signal: abortSignal })` ("Quickstart", "Custom REST API"), and "Streaming responses": "Declare `run` as an `async *` generator and yield the full cumulative content on each iteration." So a backend's HTTP/SSE answer can reach `LocalRuntime` through the same `run` and the same content parts that the stand-in's answer reaches it through. The Thread and the selector read the runtime only. The result for UI stage 5 is that of Requirement 7.4; this design lists no file for it.
- `examples/with-react-router` was not re-read in this phase (the three web reads went to F1, F2 and F4). `docs/UI_BRIEF.md`, sections 4.2 and 8, and the design of UI stage 2, F7, say it reads a backend's SSE stream "through `useExternalStoreRuntime` and `eventsource-parser`". By the official guide above, that runtime is for messages that already live in a store; this page has none, and the stage asks the runtime to own them.

### F4. The registry's Thread and what it holds

- **`thread`** (`https://r.assistant-ui.com/styles/radix-nova/thread.json`): one file, `components/assistant-ui/elements/thread.aui.tsx`; npm dependencies `@assistant-ui/react@^0.15.38`, `lucide-react`; registry dependencies `button`, `skeleton` and the assistant-ui items `attachment`, `file`, `follow-up-suggestions`, `image`, `markdown-text`, `reasoning`, `tooltip-icon-button`, `tool-fallback`, `tool-group`.
- **Its parts:** `Thread` (with a `components` prop whose `ComposerExtra` "renders in the composer's action row beside the attach button"), `ThreadRoot`, `ThreadHistorySkeleton`, `ThreadLoadEarlier`, `ThreadScrollToBottom`, `ThreadWelcome` ("How can I help you today?"), `ThreadSuggestions`, `ThreadFollowupSuggestions`, `Composer` (attachment drop zone, attachments, input, `ComposerAction`: attach, `ComposerExtra`, dictate, stop dictation, send, resume, cancel), `MessageError` (with Resume and Refresh), `AssistantMessage` (grouped parts: chain of thought, task, tool, reasoning, text, file, image, data, indicator; footer: branch picker and `AssistantActionBar`: copy, feedback, reload, "more" with export), `UserMessage` (attachments, text, `UserActionBar`: edit, branch picker), `EditComposer`, `SpokenMessage` and `BranchPicker`.
- **The running indicator** is the `case "indicator"` of `AssistantMessage`: a pulsing `●` labelled "Assistant is working". `MessagePrimitive.GroupedParts` emits it "only … while the message is running", by default "when the message has no parts yet" (`react/primitives/message/MessageGroupedParts.d.ts`). The stand-in returns the answer whole, so the indicator shows for the whole wait and the answer takes its place (Requirement 5).
- **Submitting while a run is active.** The send button: `composerSendDisabled` is true when the composer cannot send (empty or whitespace only: `isEmpty` is `!this.text.trim()`) or when "the thread is running" and the runtime has no queue (`store/primitive-predicates.js`, line 7). Enter: `ComposerPrimitive.Input` returns without submitting "when running unless queue is supported" (`react/primitives/composer/ComposerInput.js`, line 95). Escape: the input cancels the run when `canCancel`, unless `cancelOnEscape` is `false` (its default is `true`). The supplied `ComposerAction` hides the send button and shows a stop button while the run can be cancelled.
- **Its other items** add these npm packages: `tool-fallback` and `tool-group` add `tw-shimmer@^0.4.14`; `file`, `image` and `tool-group` add `class-variance-authority` (installed); the rest add `@assistant-ui/react` and `lucide-react` (installed). They add these registry files: shadcn/ui's `dialog`, `avatar`, `textarea`, and assistant-ui's `elements-attachment-state`, `elements-media-player`, `elements-href`, `elements-reasoning`, `elements-collapsible-root`, `use-copy-to-clipboard`.
- **Colour classes of Tailwind's palette in the Thread:** in `MessageError` only: `border-amber-500/40`, `bg-amber-500/10`, `text-amber-800`, `dark:text-red-200`, `dark:bg-amber-500/5`, `dark:text-amber-200` (the "stale" state of a run that another tab is writing, and its Resume button), and `hover:bg-amber-500/15`, `dark:border-amber-400/30` on that button.

### F5. Markdown

- **`markdown-text`**: one file, `components/assistant-ui/elements/markdown-text.tsx`; npm dependencies `@assistant-ui/react-markdown@^0.14.26`, `remark-gfm`, `lucide-react`; registry dependencies `tooltip-icon-button`, `use-copy-to-clipboard`. It draws a text part with `MarkdownTextPrimitive` and `remarkPlugins={[remarkGfm]}`, with Tailwind components for headings, paragraphs, lists, `strong`, tables and code, all with theme classes. It adds no HTML plugin: no `rehype-raw`.
- **Square brackets** with no link definition and no `(url)` stay text in CommonMark; GFM's autolinks take only `www.`, a scheme or an e-mail address, so `[handbook/severance.md]` is drawn as written (Requirement 9.2).

### F6. Sources

- **A source part** may be a document: `{ type: "source", sourceType: "document", id, title, mediaType, filename? }` (`types/message.d.ts`), a member of `ThreadAssistantMessagePart`, so a `ChatModelAdapter` can return it beside the text.
- **`sources`** (`components/assistant-ui/elements/sources.aui.tsx`): npm dependencies `@assistant-ui/react@^0.15.38`, `lucide-react`; registry dependencies `badge`, `elements-href`. Its `Sources` component draws one source part: a URL source as a link with a favicon or the domain's initial, a document source as a `secondary` badge with a file icon and the title, `max-w-37.5 truncate` (150 px). Its variants `info`, `warning`, `success` and `destructive` use Tailwind's palette (`bg-blue-100`, `text-amber-700`, `bg-emerald-100`, `text-red-700`, …); it exports `duckDuckGoFaviconUrl`, a URL of DuckDuckGo's icon service, "Not used by default".
- The supplied `AssistantMessage` draws no source part (`default: return null`). `groupPartByType` accepts every part type (`react/utils/groupParts.d.ts`), so `source` can be grouped under a key such as `group-sources`, which a `switch` case wraps.

### F7. The versions

| Package | Version | Why | Peers (registry) |
| --- | --- | --- | --- |
| `@assistant-ui/react` | `0.15.38`, installed; latest | the runtime and the primitives | unchanged |
| `@assistant-ui/react-markdown` | `0.14.26`, latest | Markdown of the answer (9.1), through `markdown-text` | `react ^18 \|\| ^19`, `@types/react *`, `@assistant-ui/react ^0.15.0`: all met |
| `remark-gfm` | `4.0.1`, latest | GFM in `markdown-text` (lists, tables) | — |
| `tw-shimmer` | `0.4.14`, latest | installed by `tool-fallback` and `tool-group`; used by no part that stays | decision `unused-packages` |
| shadcn/ui CLI | `4.24.1`, the project's own `shadcn` dependency | runs `add`; run from `src/ui/node_modules/.bin/shadcn` | — |

`.npmrc` holds `save-exact=true`, so `shadcn add` writes the new packages at exact versions. Every other package of `package.json` stays at its version.

### F8. The selector

shadcn/ui's `select` (Radix Select) and `label` (Radix Label), from the shadcn/ui registry for the style `radix-nova`, both on `radix-ui`, which is installed. A select can hold no empty value, which the toggle group's single mode can (a second click deselects), and shows the chosen value at rest.

### F9. Risks, reported to the engineer

1. The shadcn/ui components of `radix-nova` (`button`, `tooltip`, `badge`, `select`, `label`) were not read: the three web reads went to assistant-ui. After the install, the build applies decision `palette-classes` to their colour classes of Tailwind's palette, and stops on a colour literal (Requirement 2.2).
2. `shadcn add` may add CSS to `src/ui/src/index.css` for an item (such as an import of `tw-shimmer`). The build records the diff of `index.css` and keeps only what a kept item needs.
3. The supplied files were written for TypeScript before 7; the project's `noUnusedLocals` and `noUnusedParameters` reject an import that the trim leaves unused. The build fixes only such imports; a type error in supplied code that the trim did not cause stops the build.

## Decisions

### Answered with the requirements

`thread-extras` A, `access-default` A, `docs-place` A, `sample-shape` A (one fixed text; its facts not checked against `data/`), `browser-check` A.

### Answered: `sources-display`, how the sources list is drawn

**Answered A by the engineer: the registry's `sources` item, one badge per line.** The source parts are grouped under `group-sources`: a "Sources" heading and a numbered list, each item drawn by `Sources`. Our copy of `sources.aui.tsx` keeps its document branch only: the badge, the file icon and the title, without the 150-px truncation, so a full name such as `handbook/benefits-and-perks.md` shows. The URL branch, its favicon lookup and DuckDuckGo's URL, and the variants of `sourceVariants`, which only that branch uses, go; so does `elements-href`. It adds shadcn/ui's `badge`. The other option was a plain numbered list of names in the Thread.

### Answered: `palette-classes`, colour classes of Tailwind's palette in the supplied code

**Answered A by the engineer, with this rule:** "Where the palette has a matching colour, our copies take it from the theme, as the error display takes destructive. Where it has none, a supplied component keeps its own colour class; such a class is neither brought to the engineer nor a reason to stop the build."

"The palette" is read as the colours the theme file defines: a colour is taken "from the theme" through its variable, and this stage does not change the theme file (Requirement 2.1). The rule applies to every colour class of Tailwind's palette in a supplied file that stays, a `dark:` or state prefix included; the build applies it as follows:

| Colour family of the class | Theme variable |
| --- | --- |
| `red`, `rose` | `destructive` |
| `blue`, `sky` | `primary`; in a `ring-` or `outline-` class, `ring` |
| `slate`, `gray`, `zinc`, `neutral`, `stone` | by the class's role: `bg-` `muted`, `text-` `muted-foreground`, `border-` and `divide-` `border`, `ring-` and `outline-` `ring` |
| `white` | `background` |
| `black` | `foreground` |
| `amber`, `yellow`, `orange`, `lime`, `green`, `emerald`, `teal`, `cyan`, `indigo`, `violet`, `purple`, `fuchsia`, `pink` | none: the class stays |

The shade goes and an opacity modifier stays (`bg-red-500/10` becomes `bg-destructive/10`); a light background tint, shades 50 to 200, takes the variable at `/10` (`bg-red-100` becomes `bg-destructive/10`); a prefix stays (`dark:text-red-200` becomes `dark:text-destructive`). The report lists each class taken from the theme and each class that stays, with its file.

In the files known now: the Thread's `MessageError` takes `dark:text-destructive` for `dark:text-red-200`, and keeps its amber classes of the "stale" state, which the theme has no colour for; the amber classes of its Resume button go with the button (`thread-extras` A). The `sources` variants go with the URL branch (`sources-display` A). The shadcn/ui components are read after the install (F9.1).

### Answered: `unused-packages`, packages installed for removed parts

**Answered A by the engineer:** `tw-shimmer`, which `shadcn add` installs for `tool-fallback` and `tool-group`, is removed (`npm uninstall`), with any `index.css` line `shadcn add` wrote for it. Any other package that the install adds and the page does not use stops the build for the engineer.

### Settled in this design

1. **S1, the runtime: `LocalRuntime`** (F1): it owns the messages (1.3), and its adapter can take a backend's HTTP/SSE answer (F3).
2. **S2, the access level travels in `RunConfig.custom.accessLevel`** (F2): the selector writes it with `setRunConfig`; the adapter reads it from `runConfig`. Both read it through one function, `accessLevelOfRunConfig`, which gives the default, `employee`, when the configuration holds no value or another one. So the page opens on `employee` with an empty configuration, and nothing else sets it. A value that is not an access level falls to the lesser access, as the pipeline fails closed.
3. **S3, the answer is one message of parts:** a text part, then one `source` part of type `document` per source (`id` and `title` the name, `mediaType` `text/markdown`), in the stand-in's order (F6).
4. **S4, the selector sits in the Thread's `ComposerExtra` slot**, the extension point the Thread offers for the composer's action row (F4); `App.tsx` passes it. It is shadcn/ui's `select` with a `label` reading "Access level" (F8).
5. **S5, no cancellation:** the composer input gets `cancelOnEscape={false}`, and the stop button goes (F4). The send button always shows and is disabled while a run is active and while the input is empty, by the supplied rule (4.2, 4.4).
6. **S6, the wait: 1,500 ms**, the constant `STAND_IN_WAIT_MS` of the stand-in module (6.4).
7. **S7, no port or interface for the stand-in.** The runtime module imports the stand-in's function (7.2). An interface with one implementation would be a layer with no second user (Implementation Agent Rules, rule 8).
8. **S8, the modules of ours:** `query/` holds the contract of a query and the stand-in; `runtime/` the runtime and the run configuration; `components/` the selector beside the installed `assistant-ui/` and `ui/`. The presentation, the runtime and the source of answers keep apart (`src/ui/CLAUDE.md`, "Boundaries").

## The files

### `src/ui/package.json` (expected after the build)

`dependencies` gains `"@assistant-ui/react-markdown": "0.14.26"` and `"remark-gfm": "4.0.1"`, in alphabetical order, and nothing else (`tw-shimmer` is removed again, decision `unused-packages`). `devDependencies` and the scripts do not change. Versions newer on the build day are recorded and reported; a changed version of a package already in `package.json` stops the build.

### What `shadcn add` writes, and what stays

The build runs `src/ui/node_modules/.bin/shadcn add` with `-c` naming `src/ui`, `--yes`, and the items `@assistant-ui/thread`, `@assistant-ui/sources`, `select` and `label`. The expected files:

| File (under `src/ui/src/`) | From | Stays |
| --- | --- | --- |
| `components/assistant-ui/elements/thread.aui.tsx` | `thread` | yes, trimmed (below) |
| `components/assistant-ui/elements/markdown-text.tsx` | `markdown-text` | yes, as supplied |
| `components/assistant-ui/elements/tooltip-icon-button.tsx` | `tooltip-icon-button` | yes, as supplied |
| `components/assistant-ui/elements/sources.aui.tsx` | `sources` | yes, trimmed (below) |
| `hooks/use-copy-to-clipboard.ts` (or the path the item gives) | `use-copy-to-clipboard` | yes, as supplied |
| `components/ui/button.tsx`, `tooltip.tsx` | shadcn/ui | yes, as supplied |
| `components/ui/badge.tsx` | shadcn/ui, through `sources` | yes, as supplied |
| `components/ui/select.tsx`, `label.tsx` | shadcn/ui | yes, as supplied |
| `components/assistant-ui/elements/attachment.aui.tsx`, `file.tsx`, `follow-up-suggestions.aui.tsx`, `image.tsx`, `reasoning.aui.tsx`, `tool-fallback.aui.tsx`, `tool-group.aui.tsx` | the Thread's items | no |
| the files of `elements-attachment-state`, `elements-media-player`, `elements-href`, `elements-reasoning`, `elements-collapsible-root` | their items | no |
| `components/ui/skeleton.tsx`, `dialog.tsx`, `avatar.tsx`, `textarea.tsx`, and any other shadcn/ui component the items pull in | shadcn/ui | no |

**The rule** that decides, for every file the install writes: a file stays when a module that `App.tsx` reaches imports it after the trim; otherwise it is removed (Requirement 1.5). The build lists every file with its outcome. A file the install writes outside `src/ui/src/components/`, `src/ui/src/hooks/` or `src/ui/src/lib/` stops the build.

### `components/assistant-ui/elements/thread.aui.tsx` (trimmed)

What goes, by part (F4); every import, icon and helper that only these use goes with them:

| Part | Goes | Why |
| --- | --- | --- |
| imports of `attachment`, `file`, `follow-up-suggestions`, `image`, `reasoning`, `tool-fallback`, `tool-group`, `skeleton` | all | their parts go |
| `ThreadComponents` | the fields `ToolFallback`, `ToolGroup`, `ReasoningGroup`, `TaskGroup` | their displays go; `AssistantMessage`, `Welcome`, `Indicator` and `ComposerExtra` stay |
| `DefaultToolGroup`, `reasoningDuration`, `taskAwareGroupBy`, `TASK_GROUP_PATH`, `ThreadGroupKey`, `shouldShowComposerResume` | all | tool, task, reasoning and resume displays |
| `messageGroupBy` | its `reasoning`, `tool-call` and `standalone-tool-call` entries | replaced by `{ source: ["group-sources"] }` |
| `ThreadRoot` | `ThreadHistorySkeleton` with `isHistoryLoadingView`, `ThreadLoadEarlier`, `ThreadFollowupSuggestions`, `ThreadSuggestions` | no history, no suggestions |
| `ThreadMessage` | the `isEditing` and `isSpoken` branches | no editing, no voice |
| `SpokenMessage`, `SpokenText`, `SpokenActionBar`, `useVoiceRunPosition`, `VoiceRunPosition`, `EditComposer`, `BranchPicker`, `MessageFile`, `UserFilePart`, `UserImagePart`, `ThreadSuggestionItem`, `FOCUSABLE_SELECTOR`, `nextFocusable` | all | voice, editing, branches, files, suggestions, load earlier |
| `Composer` | `ComposerPrimitive.AttachmentDropzone` (its inner `div` stays, without the `data-[dragging=true]` classes), `ComposerAttachments` | no attachments |
| `ComposerPrimitive.Input` | nothing; gains `cancelOnEscape={false}` | S5 |
| `ComposerAction` | `ComposerAddAttachment`, dictate and stop dictation, the `AuiIf` around the send button, resume, cancel, `isSending` | S5: the send button always shows, disabled by the supplied rule; `ComposerExtra` stays |
| `MessageError` | Resume and Refresh; `dark:text-red-200` becomes `dark:text-destructive` | 1.4; `palette-classes` A |
| `AssistantMessage` | the cases `group-chainOfThought`, `group-task`, `group-tool`, `group-reasoning`, `reasoning`, `tool-call`, `data`, `file`, `image`; the `BranchPicker` of the footer | no such parts; no branches |
| `AssistantActionBar` | feedback, reload, the "more" menu with export | 1.4; copy stays |
| `UserMessage` | `UserMessageAttachments`, the `File` and `Image` components of its parts, `UserActionBar` with its wrapper, `BranchPicker` | no attachments, no editing, no branches |

What is added, in `AssistantMessage`'s `switch` (decision `sources-display`):

```tsx
case "group-sources":
  return (
    <section data-slot="aui_assistant-message-sources" aria-label="Sources" className="mt-3">
      <p className="text-muted-foreground mb-1 text-sm font-medium">Sources</p>
      <ol className="marker:text-muted-foreground flex list-decimal flex-col items-start gap-1 ps-5 text-sm">
        {children}
      </ol>
    </section>
  );
case "source":
  return (
    <li>
      <Sources {...part} />
    </li>
  );
```

The rest of the Thread (the viewport with `turnAnchor="top"`, the welcome, the messages, scroll to bottom, the composer shell and input, the send button, the text through `MarkdownText`, the indicator, the error display, the copy action, the user message) stays as supplied.

### `components/assistant-ui/elements/sources.aui.tsx` (trimmed)

Stays: `DocumentSourceIcon`; `SourceTitle` without `max-w-37.5 truncate`; `SourcesImpl` with its `document` branch only; `Sources` (memoized, `displayName` "Sources"). Goes: `sourceVariants` and the import of `cva`, `duckDuckGoFaviconUrl`, `SourceIcon`, `Source`, the URL branch, the static members `Root` and `Icon`, the import of `../utils/href`.

### `query/query-contract.ts` (new)

```ts
/**
 * The contract of one query, as the query pipeline takes and answers it:
 * the access levels, the request and the answer. The stand-in answers it in
 * UI stage 3; the server answers it from UI stage 5.
 */

/** The access levels: the keys of [access] in settings.toml, which the server checks from UI stage 5. */
export const ACCESS_LEVELS = ['employee', 'manager'] as const

export type AccessLevel = (typeof ACCESS_LEVELS)[number]

/** Selected when the page opens: the lesser access. */
export const DEFAULT_ACCESS_LEVEL: AccessLevel = 'employee'

export type QueryRequest = {
  readonly question: string
  readonly accessLevel: AccessLevel
}

export type QueryAnswer = {
  /** The answer in Markdown; each fact is followed by the name of its source in square brackets. */
  readonly text: string
  /** Each cited source name once, in the order of its first citation, as Citations.sources of the pipeline. */
  readonly sources: readonly string[]
}
```

### `query/query-stand-in.ts` (new)

```ts
/**
 * The stand-in: answers a query in the browser with one fixed sample cited
 * answer after a fixed wait, with no backend, no network and no model. Only
 * runtime/query-runtime-provider.tsx imports it. From UI stage 5, the
 * server's HTTP/SSE answer takes its place.
 */
import type { QueryAnswer, QueryRequest } from './query-contract'

/** How long the stand-in waits before it answers, so the running indicator shows. */
export const STAND_IN_WAIT_MS = 1500

const SAMPLE_SOURCES = ['handbook/severance.md', 'handbook/making-a-career.md'] as const

const SAMPLE_BODY = [
  'A real answer states each fact with the document it came from, as this sample does.',
  '',
  '**Severance** follows a formula [handbook/severance.md]:',
  '',
  '- 4 weeks of base pay [handbook/severance.md];',
  '- 2 more weeks for each completed year of service [handbook/severance.md];',
  '- at most 16 weeks in total [handbook/severance.md].',
  '',
  'How a promotion is decided is described in the career guide [handbook/making-a-career.md].',
].join('\n')

export async function answerQuery(request: QueryRequest): Promise<QueryAnswer> {
  await new Promise<void>((resolve) => setTimeout(resolve, STAND_IN_WAIT_MS))
  return { text: `${demonstrationLine(request)}\n\n${SAMPLE_BODY}`, sources: SAMPLE_SOURCES }
}

function demonstrationLine({ question, accessLevel }: QueryRequest): string {
  return (
    '**Demonstration answer:** the stand-in in the browser wrote it; no RAG pipeline ran. ' +
    `Access level: \`${accessLevel}\`. Question: ${literalMarkdown(question)}`
  )
}

/** The text with its line breaks as spaces and every ASCII punctuation mark escaped, so Markdown shows it as typed. */
function literalMarkdown(text: string): string {
  return text.trim().split(/\s+/).join(' ').replace(/[!-/:-@[-`{-~]/g, '\\$&')
}
```

The sample's facts come from an answer of the pipeline in `evals/results/v2/prompt-0.2.0/` and are not checked against `data/` (decision `sample-shape`). Its two sources are files of `data/handbook/` (8.5), each cited name once in the order of first citation (8.6). CommonMark lets a backslash escape any ASCII punctuation mark, so the question's `*`, `_`, `[`, `<` and the rest show as typed, and no HTML forms from it (8.2, 9.6).

### `runtime/access-level-run-config.ts` (new)

```ts
/**
 * How the access level travels with a run: in the custom field of
 * assistant-ui's RunConfig, which the composer holds and the runtime passes,
 * as it was when the question was sent, to the chat model adapter.
 */
import type { RunConfig } from '@assistant-ui/react'
import { ACCESS_LEVELS, DEFAULT_ACCESS_LEVEL, type AccessLevel } from '@/query/query-contract'

const ACCESS_LEVEL_KEY = 'accessLevel'

/** The run configuration that carries the access level. */
export function runConfigWithAccessLevel(accessLevel: AccessLevel): RunConfig {
  return { custom: { [ACCESS_LEVEL_KEY]: accessLevel } }
}

/** The access level a run configuration carries; the default when it carries none or another value. */
export function accessLevelOfRunConfig(runConfig: RunConfig): AccessLevel {
  const value = runConfig.custom?.[ACCESS_LEVEL_KEY]
  return ACCESS_LEVELS.find((accessLevel) => accessLevel === value) ?? DEFAULT_ACCESS_LEVEL
}
```

### `runtime/query-runtime-provider.tsx` (new; the runtime module)

```tsx
/**
 * The runtime of the chat: assistant-ui's LocalRuntime, which owns the
 * messages. Its chat model adapter passes the newest question and the access
 * level of its run configuration (RunConfig.custom.accessLevel, set by the
 * access-level selector) to the stand-in, and returns the answer as one
 * message: the text, then one document source per cited file.
 * From UI stage 5, the server's HTTP/SSE answer takes the stand-in's place;
 * the chat's components do not change.
 */
import type { ReactNode } from 'react'
import {
  AssistantRuntimeProvider,
  useLocalRuntime,
  type ChatModelAdapter,
  type ThreadAssistantMessagePart,
  type ThreadMessage,
} from '@assistant-ui/react'
import type { QueryAnswer } from '@/query/query-contract'
import { answerQuery } from '@/query/query-stand-in'
import { accessLevelOfRunConfig } from './access-level-run-config'

const queryChatModelAdapter: ChatModelAdapter = {
  async run({ messages, runConfig }) {
    const answer = await answerQuery({
      question: newestQuestion(messages),
      accessLevel: accessLevelOfRunConfig(runConfig),
    })
    return { content: answerParts(answer) }
  },
}

/** The text of the newest user message: each question is a request of its own. */
function newestQuestion(messages: readonly ThreadMessage[]): string {
  const message = messages.findLast((candidate) => candidate.role === 'user')
  return (message?.content ?? []).map((part) => (part.type === 'text' ? part.text : '')).join('')
}

/** The answer text, then one document source part per source, in the answer's order. */
function answerParts(answer: QueryAnswer): ThreadAssistantMessagePart[] {
  return [
    { type: 'text', text: answer.text },
    ...answer.sources.map((name) => ({
      type: 'source' as const,
      sourceType: 'document' as const,
      id: name,
      title: name,
      mediaType: 'text/markdown',
    })),
  ]
}

export function QueryRuntimeProvider({ children }: { readonly children: ReactNode }) {
  const runtime = useLocalRuntime(queryChatModelAdapter)
  return <AssistantRuntimeProvider runtime={runtime}>{children}</AssistantRuntimeProvider>
}
```

### `components/access-level-select.tsx` (new)

```tsx
/** The access level of the next question, in the composer's action row: the Thread's ComposerExtra slot. */
import { useAui, useAuiState } from '@assistant-ui/react'
import { Label } from '@/components/ui/label'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { ACCESS_LEVELS } from '@/query/query-contract'
import { accessLevelOfRunConfig, runConfigWithAccessLevel } from '@/runtime/access-level-run-config'

export function AccessLevelSelect() {
  const aui = useAui()
  const accessLevel = useAuiState((state) => accessLevelOfRunConfig(state.composer.runConfig))
  const selectAccessLevel = (value: string) => {
    const chosen = ACCESS_LEVELS.find((candidate) => candidate === value)
    if (chosen) aui.composer.setRunConfig(runConfigWithAccessLevel(chosen))
  }
  return (
    <div className="flex items-center gap-2">
      <Label htmlFor="access-level" className="text-muted-foreground text-sm">
        Access level
      </Label>
      <Select value={accessLevel} onValueChange={selectAccessLevel}>
        <SelectTrigger id="access-level" size="sm">
          <SelectValue />
        </SelectTrigger>
        <SelectContent>
          {ACCESS_LEVELS.map((level) => (
            <SelectItem key={level} value={level}>
              {level}
            </SelectItem>
          ))}
        </SelectContent>
      </Select>
    </div>
  )
}
```

`aui.composer.setRunConfig` follows the form of the installed version, in which `ComposerPrimitive.Input` calls `aui.composer.getState()`, `aui.composer.send(…)` and `aui.composer.setText(…)`. The props of `SelectTrigger` (such as `size`) are those of the installed `select.tsx`; a prop it lacks is left out.

### `App.tsx` (changed)

```tsx
import { AccessLevelSelect } from '@/components/access-level-select'
import { Thread, type ThreadComponents } from '@/components/assistant-ui/elements/thread.aui'
import { QueryRuntimeProvider } from '@/runtime/query-runtime-provider'

const THREAD_COMPONENTS: ThreadComponents = { ComposerExtra: AccessLevelSelect }

function App() {
  return (
    <QueryRuntimeProvider>
      <main className="flex h-svh flex-col">
        <h1 className="border-border text-foreground border-b px-4 py-3 text-lg font-semibold">NovaOps RAG</h1>
        <div className="min-h-0 flex-1">
          <Thread components={THREAD_COMPONENTS} />
        </div>
      </main>
    </QueryRuntimeProvider>
  )
}

export default App
```

`main.tsx`, `lib/utils.ts`, `index.html`, `vite.config.ts`, the `tsconfig` files and the theme file do not change. `index.css` changes only by a line that `shadcn add` writes for a kept item (F9.2).

### `docs/PROJECT_MAP.md` (decision `docs-place` A)

The tree: under `docs/ui-stages/`, the line `ui-stage-3-chat-on-a-stand-in.md`; under `src/ui/src/`, the folders `query/` (`query-contract.ts`, `query-stand-in.ts`), `runtime/` (`query-runtime-provider.tsx`, `access-level-run-config.ts`), `components/` (`access-level-select.tsx`, `assistant-ui/elements/` with the files that stay, `ui/` with the files that stay) and `hooks/` (`use-copy-to-clipboard.ts`), as the build leaves them.

The table, rows changed:

| Path | Holds | Purpose |
| --- | --- | --- |
| `src/ui/` | The frontend, an npm project of its own: Vite, React, TypeScript, Tailwind CSS 4, the shadcn/ui infrastructure and assistant-ui; today the chat on a stand-in: a question with its access level, the running indicator, then a sample cited answer, all in the browser | (unchanged) |
| `src/ui/src/main.tsx`, `App.tsx` | The entry module and the page: the heading and the chat, inside the runtime's provider | What the browser runs |
| `src/ui/src/lib/utils.ts` | `cn`, the class-merging helper of shadcn/ui | Used by the installed components |

The table, rows added:

| Path | Holds | Purpose |
| --- | --- | --- |
| `src/ui/src/query/` | `query-contract.ts`, the contract of one query: the two access levels and the default, `employee`, the request and the answer; `query-stand-in.ts`, the stand-in, which answers every request in the browser after 1.5 seconds with one fixed sample cited answer whose first line names the access level and repeats the question, with no backend and no model | The answer of a question; from UI stage 5, the server's HTTP/SSE answer takes the stand-in's place |
| `src/ui/src/runtime/` | `query-runtime-provider.tsx`, the runtime: assistant-ui's `LocalRuntime`, which owns the messages, with a `ChatModelAdapter` that passes the newest question and its access level to the stand-in and returns the answer as text and document sources; `access-level-run-config.ts`, how the access level travels with a run, in `RunConfig.custom` | The one module that imports the stand-in; its head comment says what takes the stand-in's place in UI stage 5 |
| `src/ui/src/components/` | `access-level-select.tsx`, the access-level selector, in the composer's action row; `assistant-ui/elements/`, assistant-ui's components from its registry: the Thread, trimmed to this page's chat, with the sources list below each answer, the Markdown text, the sources and the tooltip button; `ui/`, the shadcn/ui components they use | The chat; installed with the shadcn/ui CLI from the registries of `components.json`, then trimmed |
| `src/ui/src/hooks/` | `use-copy-to-clipboard.ts`, from assistant-ui's registry | The copy button of a code block in the Markdown text |

The runtime module's head comment, above, is the documentation of the runtime and the stand-in's integration (12.3).

## The order of the build

1. Record the state: `uv run pytest`; `git status --porcelain`; the SHA-256 of `src/ui/CLAUDE.md`, the theme file, `vite.config.ts`, `index.html`, `components.json`, the three `tsconfig` files, `main.tsx`, `lib/utils.ts` and the `Makefile`; `package.json`'s direct dependencies.
2. Read `shadcn add --help` of the installed CLI for the flags; run `shadcn add` (F7, "What `shadcn add` writes"). Record the new files, and the diffs of `package.json`, `index.css` and `components.json`.
3. Trim the Thread (and `sources` with A); write `query/`, `runtime/`, the selector and `App.tsx`.
4. Remove the files the rule removes; `npm uninstall tw-shimmer` in `src/ui/` (decision `unused-packages`), and the lines of `index.css` written for removed items. Apply decision `palette-classes` to the files that stay.
5. `make build`; then `make ui-setup` and `make build` again; `npm ls --all`.
6. The checks without a browser (V1 to V12).
7. `docs/PROJECT_MAP.md`.
8. `make dev`, and the engineer's browser check (V13).
9. The report.

## Verification plan

| # | Check | Expected | Requirements |
| --- | --- | --- | --- |
| V1 | `uv run pytest` before and after | the same counts | 13.4; Done 14 |
| V2 | `shadcn add` output, new files, `package.json` diff | the files and packages of "What `shadcn add` writes" and F7; nothing outside `components/`, `hooks/`, `lib/` | 1.2, 10.2, 10.4 |
| V3 | after step 4: every file under `src/ui/src/components/` and `src/ui/src/hooks/` named in an import of another module under `src/ui/src/` | each one is; the list of removed files | 1.5 |
| V4 | `make build`; `make ui-setup` then `make build`; `npm ls --all` in `src/ui/`; `git diff -- src/ui/package.json src/ui/package-lock.json` after `make ui-setup` | exit 0 each; no diff | 10.1, 11.3; Done 13 |
| V5 | `package.json`: every version exact; the direct dependencies listed | no `^`, `~` or range; F7's list; none of 10.3 or 10.5 | 10.1, 10.3, 10.5 |
| V6 | `grep -rn query-stand-in src/ui/src` | `runtime/query-runtime-provider.tsx` only | 7.2, 7.3; Done 11 |
| V7 | `grep -rnE 'fetch\|XMLHttpRequest\|WebSocket\|EventSource\|sendBeacon\|https?://' src/ui/src src/ui/index.html`; `grep -rnE 'localStorage\|sessionStorage\|indexedDB\|document\.cookie' src/ui/src` | the theme file's source URL only; nothing | 4.9, 6.2; Done 12 |
| V8 | the colour classes of Tailwind's palette (`(text\|bg\|border\|ring\|outline\|fill\|stroke\|from\|via\|to\|decoration\|caret\|divide\|placeholder\|shadow\|marker)-(slate\|gray\|zinc\|neutral\|stone\|red\|orange\|amber\|yellow\|lime\|green\|emerald\|teal\|cyan\|sky\|blue\|indigo\|violet\|purple\|fuchsia\|pink\|rose\|white\|black)`) and colour literals (`#[0-9a-fA-F]{3,8}\b`, `rgba?\(`, `hsla?\(`, `oklch\(`) in `src/ui/src` outside the theme file; the theme file's SHA-256 | no class of a family that the table of `palette-classes` maps to a variable; each class that stays listed with its file; no colour literal; the SHA-256 of step 1 | 2.1, 2.2 |
| V9 | `grep -rnE 'ActionBarPrimitive\.(Edit\|Reload\|RefreshRun\|Resume\|ExportMarkdown\|Feedback)\|ActionBarMorePrimitive\|BranchPicker\|ComposerPrimitive\.(Cancel\|Dictate\|StopDictation\|AttachmentDropzone\|Resume)\|Attachment\|Suggestion\|LoadEarlier' src/ui/src`; `grep -n cancelOnEscape` on the Thread | nothing; `cancelOnEscape={false}` | 1.4, 4.4 |
| V10 | the stand-in quoted: `STAND_IN_WAIT_MS`, the sample's sources | `1500`; two files of `handbook/` | 6.4, 8.4, 8.5; Done 7, 8 |
| V11 | `git diff --exit-code` on `src/rag_advanced tests evals scripts data devenv .agents .claude .kiro/steering settings.toml pyproject.toml uv.lock Makefile README.md CLAUDE.md src/CLAUDE.md src/ui/CLAUDE.md docs/UI_BRIEF.md docs/HOMEWORK_BRIEF.md docs/ENGINEERING_CASE_STUDY.md docs/ui-stages`; the SHA-256 of step 1; `git status --porcelain`; `git check-ignore` on `src/ui/node_modules` and `src/ui/dist` | exit 0; equal (`index.css` apart, F9.2); the change set of 13.1 and the untracked files of step 1 apart; both ignored | 1.6, 11.1, 11.2, 11.4, 13.1, 13.2, 13.5 |
| V12 | the new rows of `docs/PROJECT_MAP.md` and the runtime module's head comment quoted | the texts above, fitted to the files that stayed | 12; Done 15 |
| V13 | `make dev` in the background; `lsof -nP -iTCP:5173 -sTCP:LISTEN`; `curl -s http://127.0.0.1:5173/` | `127.0.0.1:5173` listening; `<title>NovaOps RAG</title>` | 11.2; Done 1 |
| V14 | the engineer's browser check, below | each line reported by the engineer | 14.2 |

### The engineer's browser check (V14)

At `http://127.0.0.1:5173`, in the engineer's own browser:

1. The heading "NovaOps RAG" at the top, the chat below it with "How can I help you today?", the composer at the bottom; light grey background, dark text (Done 2).
2. "Access level" beside the send button shows `employee`; its menu holds `employee` and `manager` (3.1, 3.2; Done 4).
3. With the input empty, or holding only spaces, the send button is disabled and Enter sends nothing (4.2).
4. Type "How do promotions work?" and press Enter: the question appears as your message; the input is empty (4.1, 4.3; Done 3, 6).
5. During the 1.5-second wait: a pulsing dot where the answer will be (Done 7); type more text: the send button stays disabled and Enter sends nothing; there is no stop button, and Escape stops nothing (4.4; Done 10).
6. The answer replaces the dot. Its first line: "Demonstration answer: …", `employee`, and the question. Then "Severance" in bold, a list of three items, citations in square brackets that are not links; below, "Sources", `1. handbook/severance.md`, `2. handbook/making-a-career.md`, full names (8, 9; Done 5, 8).
7. Choose `manager`, ask a second question with the send button: the answer names `manager`; the first question and answer stay above it (3.4, 4.7; Done 5, 9).
8. Ask a third question without touching the selector: it still names `manager` (3.2). Ask a fourth and switch to `employee` during its wait: its answer names `manager` (3.5).
9. Ask `What is *PTO* <b>now</b>?`: the first line shows the asterisks and `<b>now</b>` as typed (8.2, 9.6).
10. Each new question and answer is scrolled into view; scroll up through the conversation; the scroll-to-bottom button brings you back (1.7; Done 9).
11. Under the last answer, the copy action copies it; no other control under any message, and none to edit, regenerate, switch branches, attach, dictate, give feedback or export anywhere (1.4).
12. Reload: the conversation is empty and the selector shows `employee` (3.2, 4.9).
13. The console shows no error; every request in the network panel goes to `127.0.0.1:5173` (Done 12).

The build records the engineer's words for each line and claims none the engineer did not report.

## Error handling: where the build stops

The build stops, reports and waits for the engineer when:

1. `shadcn add` fails, asks a question with no terminal to answer it, writes a file outside `components/`, `hooks/` or `lib/`, changes `components.json`, or changes the version of a package already in `package.json`.
2. The install adds an npm package other than those of F7 (decision, as in UI stage 2).
3. A file that stays holds a colour literal, or uses a CSS variable the theme file does not define (2.1, 2.2). A colour class of Tailwind's palette is not a stop: it takes the theme's colour or stays, by decision `palette-classes`.
4. Supplied code fails the type check for a reason the trim did not cause (F9.3).
5. `make build`, `make ui-setup`, `npm ls --all` or `uv run pytest` fails, or the test counts differ from step 1.
6. A check of V5 to V11 finds something other than its expected result.

A mismatch found in `docs/UI_BRIEF.md`, `README.md` or a stage document is reported with its line and a proposed wording, not edited: section 9 of `docs/UI_BRIEF.md` ("UI stage 3 is next"); its sections 4.2 and 8, which name `useExternalStoreRuntime` for the official example while this page uses `LocalRuntime` (F3).

## Cost

No model call and no paid service. `shadcn add` reads the public registries of shadcn/ui and assistant-ui, and npm installs from the public npm registry, at no charge. The size of `src/ui/node_modules/` before and after is reported.
