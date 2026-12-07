# Design: UI stage 2, Frontend foundation

## Overview

The stage adds one npm project, `src/ui/`, built from Vite's official `react-ts` template: React 19, TypeScript 7, Vite 8, Tailwind CSS 4 through its Vite plugin, the shadcn/ui infrastructure written by `shadcn init`, the IntelliJ Light theme in one CSS file of ours, and `@assistant-ui/react`, installed and compiled but not used by the page. The page is one heading, "NovaOps RAG", on the palette's background. The root `Makefile` gains `ui-setup`, `dev` and `build`; `README.md`, "Development", and `docs/PROJECT_MAP.md` document them. Nothing of the Python code changes, nothing calls a model, and nothing is committed.

```mermaid
flowchart LR
    browser["browser"] -- "127.0.0.1:5173" --> vite["Vite dev server<br/>vite.config.ts: host, port, strictPort"]
    vite --> html["index.html<br/>title NovaOps RAG"]
    html --> main["src/main.tsx"]
    main --> app["src/App.tsx<br/>h1 NovaOps RAG"]
    main --> css["src/index.css<br/>Tailwind, animations, shadcn/ui CSS,<br/>@theme inline, base layer"]
    css --> theme["src/intellij-light-theme.css<br/>the palette's values"]
    aui["@assistant-ui/react<br/>installed, compiled by the check of V8,<br/>not imported by the page"]
```

## How the approved requirements are read

The design does not rewrite the approved requirements; where their words leave room, it reads them as follows.

1. **Requirement 4.7, "no `.dark` class".** Read: no rule that holds dark values, and nothing that sets the class `dark` on an element. The line `@custom-variant dark (&:is(.dark *));`, which `shadcn init` writes, stays: it makes Tailwind's `dark:` utilities depend on a `.dark` ancestor, which never exists. Without it, Tailwind 4 makes `dark:` follow `prefers-color-scheme`, and the `dark:` classes of assistant-ui's components in UI stage 3 (such as `dark:text-red-200`) would turn on for a visitor whose system is dark, against 4.7.
2. **Requirement 6.4, "name no URL of another origin".** Read: the page's sources, `src/ui/index.html` and the files under `src/ui/src/`, name no URL that the page could request. The source URL in the theme file's comment, which 4.5 requires, is attribution and is not requested. Configuration files are not page sources: the `$schema` and registry URLs of `components.json` are read by the shadcn/ui CLI when a stage adds a component, and the template's comment `// https://vite.dev/config/` in `vite.config.ts` is not requested.
3. **Requirement 2.2, "on a tree without `node_modules/`".** `npm ci` deletes an existing `node_modules/` before it installs, so `make ui-setup` always installs on a tree without it. V3 also runs it after V5 has deleted `node_modules/`.
4. **Requirement 8.6, "the `.PHONY` line".** Read as a `.PHONY` line: the new targets get a `.PHONY` line of their own, so the existing line stays as it is and the `Makefile` diff adds lines only (Done when 13).
5. **Done when 11, "with Weaviate and Docker stopped".** The build runs no Docker command (Requirement 11.3), so it cannot stop them. It records with `lsof` whether anything listens on Weaviate's ports, `127.0.0.1:8080` and `127.0.0.1:50051` (`devenv/docker/compose.yaml`); the proof that the page needs neither is the engineer's network check (every request to `127.0.0.1:5173`) and the search of V11. If Weaviate is running, the report says so.
6. **Requirement 1.5 and `src/lib/`.** `src/lib/utils.ts`, the `cn` helper, is the shadcn/ui infrastructure of 3.2, so its folder is allowed.
7. **Requirement 5.3, "IF it leaves a file".** The check of V8 leaves no file (D10), so no decision on keeping one is needed.

## Research findings

The stage asks to investigate the current official documentation of React 19, TypeScript, Vite, Tailwind CSS 4, shadcn/ui and assistant-ui. Read on 2026-12-07.

Sources:

- the npm registry, through `npm view <package> version engines peerDependencies`, for every package below;
- Vite's template: the files of `create-vite@9.4.0/template-react-ts` and its CLI, `create-vite@9.4.0/dist/index.js`, on unpkg;
- shadcn/ui: `ui.shadcn.com/docs/installation/vite`, `/docs/cli`, `/docs/theming`, `/docs/components-json`, `/docs/tailwind-v4`, `/docs/registry/namespace`;
- assistant-ui: `assistant-ui.com/docs/installation.md`, `/docs/cli.md`, `/docs/manual-installation.md`, `/docs/guides/styling.md`; the registry item `r.assistant-ui.com/thread.json` and the shadcn/ui items it needs (`button`, `skeleton`, `tooltip`); the official example `examples/with-react-router` of `github.com/assistant-ui/assistant-ui`;
- TypeScript: "Announcing TypeScript 7.0" and "Announcing TypeScript 6.0" on `devblogs.microsoft.com/typescript/`;
- Kiro Crew: the local checkout `/Users/lissdx/dev/worktrees/kirocrew-ref-d8aee99`, at revision `d8aee993243489b4cbfb5fa4b91151dfbf39d7d3`: the palette, `LICENSE` and `NOTICE`.

### F1. The versions

Every direct dependency, at its latest version on the registry on 2026-12-07. The template's ranges (`^19.3.1`, `~7.0.2`, `^8.4.0`, …) resolve to these.

| Package | Version | Why | Peer dependencies and engines (registry) |
| --- | --- | --- | --- |
| `react`, `react-dom` | `19.3.1` | the template; Requirement 1 | `react-dom` needs `react ^19.3.1` |
| `@types/react` | `19.3.3` | the template | none |
| `@types/react-dom` | `19.3.0` | the template | `@types/react ^19.3.0` |
| `@types/node` | `26.6.11` | the template; the `@` alias in `vite.config.ts` | dist-tag `ts7.0` is `26.6.11` |
| `typescript` | `7.0.2` | the template; the type check of `make build` | Node `>=16.20.0` |
| `vite` | `8.4.1` | the template | Node `^20.19.0 \|\| >=22.12.0`; optional peer `@types/node ^20.19.0 \|\| >=22.12.0` |
| `@vitejs/plugin-react` | `6.3.1` | the template | `vite ^8.0.0`; Node `^20.19.0 \|\| >=22.12.0` |
| `tailwindcss`, `@tailwindcss/vite` | `4.3.5` | Requirement 3.1 | `@tailwindcss/vite` needs `vite ^5.2.0 \|\| ^6 \|\| ^7 \|\| ^8` |
| `@assistant-ui/react` | `0.15.38` | Requirement 5.1; MIT | `react ^18 \|\| ^19`, `react-dom ^18 \|\| ^19`, `@types/react *`, `@types/react-dom *` |

Installed by `shadcn init` and kept (decision `init-extras`, answer A); the docs do not list them, so this is what the build expects, and V2 records what it finds: `clsx` `2.1.1` and `tailwind-merge` `3.7.3` (the `cn` helper), `class-variance-authority` `0.7.1` (the variants of shadcn/ui's components), `tw-animate-css` `1.4.0` ("New projects will have `tw-animate-css` installed by default", shadcn/ui's Tailwind v4 page), `lucide-react` `1.88.0` (the icon library of `components.json`, peer `react ^16.5.1 … || ^19.0.0`), and `shadcn` `4.24.1`, whose `shadcn/tailwind.css` init imports into the CSS ("When you run `init`, shadcn adds `@import "shadcn/tailwind.css";`", CLI page).

Command-line tools (Requirement 2.7): `create-vite` `9.4.0` and `shadcn` `4.24.1` (Node `>=20.18.1`).

Brought in by `@assistant-ui/react`, not direct: `radix-ui` `^1.8.1` (peers `react`, `react-dom` `^16.8 … ^19.0`), `zustand`, `zod`, `assistant-stream`, `@assistant-ui/core`, `@assistant-ui/store`, `@assistant-ui/tap`, `react-textarea-autosize`, `safe-content-frame` and `assistant-cloud`. `assistant-cloud` is the client library of assistant-ui's hosted service; it is installed as a dependency of the package, but nothing configures or calls the service (Requirement 5.5 forbids adding the service, and V11 searches for calls).

No peer dependency conflicts: every peer range above takes the chosen versions. V2 confirms it with `npm ls --all`.

### F2. Node.js and npm

The strictest `engines` of the direct packages is `^20.19.0 || >=22.12.0` (Vite 8.4.1, `@vitejs/plugin-react` 6.3.1). The README asks for **Node.js 22.12 or later, with the npm it ships**, and leaves out the 20 line, which reached its end of life on 2026-04-30 (the Node.js release schedule; from knowledge, not re-checked in this session). This machine has Node.js `v26.0.0` and npm `11.12.1`, which meet it. V2 lists every distinct `engines.node` in `package-lock.json` and reports any that 22.12.0 does not meet.

### F3. Vite's template, `create-vite` 9.4.0

- Files: `index.html`, `package.json`, `vite.config.ts`, `tsconfig.json`, `tsconfig.app.json`, `tsconfig.node.json`, `src/main.tsx`, `src/App.tsx`, `src/index.css`, `src/App.css`, `src/assets/` (`hero.png`, `react.svg`, `vite.svg`), `public/` (`favicon.svg`, `icons.svg`), `README.md`, `_gitignore` and `_oxlintrc.json`; the CLI writes the last two as `.gitignore` and `.oxlintrc.json`.
- `tsconfig.app.json` uses `moduleResolution: "bundler"`, `types: ["vite/client"]` and no `baseUrl` or `paths`; `tsconfig.node.json` includes `vite.config.ts` with `types: ["node"]`; `tsconfig.json` has `"files": []` and references both.
- The CLI's flags: `-t, --template`, `-i, --immediate` (install and start), `--eslint`, `--devtools`, `--overwrite`, `--interactive / --no-interactive`. In a non-empty target directory, non-interactive mode either cancels or, with `--overwrite`, removes every entry but `.git`; only interactive mode offers "Ignore files and continue". So the template cannot be written into `src/ui/` without putting `src/ui/CLAUDE.md` at risk (D2).

### F4. TypeScript 7

- "`baseUrl` is no longer supported, and `paths` can be updated to be relative to the project root instead of `baseUrl`." shadcn/ui's Vite guide adds `"baseUrl": "."` to `tsconfig.json` and `tsconfig.app.json`: under TypeScript 7 that is an error. **Compatibility problem, reported:** the design writes `paths` without `baseUrl` (D1).
- `tsc -b` is supported (`--builders` controls parallel project-reference builds).
- "While TypeScript 7.0 is here, it does not ship with an API." Tools that import `typescript` as a library do not work with 7.0; the post recommends `@typescript/typescript6` beside it for them. assistant-ui's example does that (`"typescript": "npm:@typescript/typescript6@^6.0.2"`, `"typescript-7": "npm:typescript@^7.0.2"`), for its React Router tools. This project runs no such tool: Vite 8 and `@vitejs/plugin-react` 6 do not use the TypeScript API, and the shadcn/ui CLI runs from its own install through `npx`. **Risk, reported:** if a tool fails on TypeScript 7, the build stops (Error handling).
- Removed options the template does not use: `target: es5`, `moduleResolution: node/node10/classic`, `module: amd/umd/systemjs/none`, `downlevelIteration`, `esModuleInterop: false`. New defaults the template already sets explicitly: `module`, `types`.

### F5. Tailwind CSS 4

Through the Vite plugin `@tailwindcss/vite`, with `@import "tailwindcss";` in the CSS, as shadcn/ui's Vite guide installs it ("Replace everything in `src/index.css` with the following: `@import "tailwindcss";`"). No `tailwind.config` file: "For Tailwind CSS v4, leave this blank" (`components.json`).

### F6. shadcn/ui on Vite

- The guide's order: Tailwind and its plugin, `src/index.css` with `@import "tailwindcss";`, the `@/*` alias in `tsconfig.json` and `tsconfig.app.json`, `@types/node`, the alias and the plugin in `vite.config.ts`, then `shadcn init`.
- `shadcn init` flags: `-t, --template` (`vite` among them), `-b, --base` (`base`, `radix`, `aria`), `-p, --preset`, `-y, --yes` (skips the confirmation), `-d, --defaults` (`--template=next --preset=nova`, not for Vite), `-c, --cwd`, `--css-variables`, `--no-monorepo`. The docs do not say that a set of flags makes init fully non-interactive.
- init "installs dependencies, adds the `cn` util and configures CSS variables", writes `components.json`, and adds `@import "shadcn/tailwind.css";` to the CSS. Its default CSS defines, in `oklch`: `--radius`, `--background`, `--foreground`, `--card`, `--card-foreground`, `--popover`, `--popover-foreground`, `--primary`, `--primary-foreground`, `--secondary`, `--secondary-foreground`, `--muted`, `--muted-foreground`, `--accent`, `--accent-foreground`, `--destructive`, `--border`, `--input`, `--ring`, `--chart-1` to `--chart-5` and eight `--sidebar-*`; a `.dark` block with the same names; `@custom-variant dark (&:is(.dark *));`; an `@theme inline` block mapping `--color-<name>: var(--<name>)` and the radii; and `@layer base { * { @apply border-border outline-ring/50; } body { @apply bg-background text-foreground; } }`.
- `components.json`: `style`, `baseColor` and `cssVariables` "cannot be changed after initialization". `registries` maps a namespace to a URL template; "Registries must be explicitly configured in `components.json`".

### F7. assistant-ui

- **The CLI is not the way for this stage.** `npx assistant-ui init` runs `shadcn init`, then "Add the default assistant-ui components (thread, composer, etc.)" — the chat of UI stage 3 — and exits if `components.json` already exists; `create` scaffolds a new Next.js project; and run by a coding agent outside a setup session, "`init`, `create` and `add` stop with exit code 2".
- **The manual installation** installs the packages with npm and adds "the assistant-ui registry to your `components.json` so the shadcn CLI resolves components for your style":

  ```json
  {
    "registries": {
      "@assistant-ui": "https://r.assistant-ui.com/styles/{style}/{name}.json"
    }
  }
  ```

- **Styles:** "Styles whose name starts with `base-` receive Base UI flavored components; all other styles receive the Radix flavored ones." `shadcn init` defaults to Base UI styles (such as `base-nova`). The official example uses `"style": "new-york"` (Radix). This is decision `component-base`.
- **The Thread component** (`thread.json`) depends on `@assistant-ui/react@^0.15.38` and `lucide-react`, needs shadcn/ui's `button` and `skeleton`, and uses the variables `--background`, `--foreground`, `--muted`, `--muted-foreground`, `--accent`, `--accent-foreground`, `--popover`, `--popover-foreground`, `--destructive`, `--border` and `--ring`; `button` adds `--primary`, `--primary-foreground`, `--secondary`, `--secondary-foreground` and `--input`; `tooltip` and `skeleton` use `--foreground`, `--background` and `--accent`. None uses a chart or sidebar variable. Thread also uses `tw-animate-css` classes and `tw-shimmer`; both concern UI stage 3.
- **Versions:** the docs state no React, TypeScript, Vite or Tailwind CSS constraint. The official example runs React `^19.3.1`, Vite `^8.4.0`, Tailwind CSS `^4.3.5`, `tw-animate-css` `^1.4.0`, `lucide-react` `^1.85.0`.

### F8. Compatibility problems and risks, reported to the engineer

1. shadcn/ui's Vite guide writes `baseUrl`, which TypeScript 7 rejects (F4). Resolved by D1; whether the shadcn/ui CLI accepts the alias without `baseUrl` is not documented, and the build stops if it does not.
2. TypeScript 7 has no library API (F4). No tool of this stage needs it; the build stops if one does.
3. `create-vite` cannot write into the non-empty `src/ui/` without deleting `src/ui/CLAUDE.md` (F3). Resolved by D2.
4. The assistant-ui CLI refuses agents and adds the chat (F7). Resolved by D3.
5. What `shadcn init` installs, and whether it runs without a question in a shell with no terminal, is not documented (F6). The build records what it installs (V2) and stops if it asks.
6. `@assistant-ui/react` brings `assistant-cloud`, a client library of a hosted service, as a dependency (F1). It is not configured or called.

## Decisions

### Answered: `component-base`, the component library of shadcn/ui

`shadcn init --base` chooses Radix or Base UI, and through it the `style` of `components.json`, which "cannot be changed after initialization". assistant-ui serves both flavours (F7).

- **A (recommended): Radix,** `--base radix`. `@assistant-ui/react` already depends on `radix-ui` (F1), so shadcn/ui's Radix components use a package that is in the tree anyway; the official example uses a Radix style; the registry gives Radix-flavoured components to every style not starting `base-`.
- **B: Base UI,** `--base base`, a `base-` style, shadcn/ui's current default. UI stage 3 adds `@base-ui/react` (the manual installation lists it), beside `radix-ui`, which `@assistant-ui/react` brings either way.

**Answered A by the engineer:** Radix, `--base radix`. The texts below follow it.

### Answered: `init-extras`, the packages `shadcn init` installs that the empty page does not use

Requirement 2.6 brings them to the engineer. The page's build uses `tailwindcss`, `tw-animate-css` and `shadcn` (their CSS is imported by `src/index.css`); `clsx` and `tailwind-merge` serve `cn`, which no file of the page calls; `class-variance-authority` and `lucide-react` serve only components. A font package, if init installs one, is removed under Requirement 4.8 either way.

- **A (recommended): keep what init installs, apart from a font package.** It is the infrastructure of Requirement 3.2, and shadcn/ui's registry items expect it: `button` uses `class-variance-authority` and lists only `radix-ui`. The report lists each package with its reason.
- **B: keep only what the page's build uses;** remove `class-variance-authority`, `lucide-react`, and `clsx` and `tailwind-merge` with `cn`. UI stage 3 adds them again; for packages that a registry item does not list, by hand.

**Answered A by the engineer:** keep what init installs, apart from a font package. The texts below follow it.

### Answered: `unmapped-variables`, shadcn/ui's chart and sidebar variables

The palette has no chart colours and no sidebar colours (Requirement 4.3); no component of this stage or of assistant-ui's Thread uses them (F7).

- **A (recommended): leave them out.** The build removes `--chart-1` to `--chart-5` and the eight `--sidebar-*` from the CSS that init writes, with their `@theme inline` lines, so no utility points to an undefined variable. A later stage that needs them maps them from the palette then.
- **B: map them now:** the sidebar variables to the palette's panel family (`--panel`, `--text-strong`, `--accent`, `--accent-fg`, `--bg-hover`, `--border`, `--ring`); `--chart-1` to `--chart-5` to its five hues (`--accent`, `--ok`, `--warn`, `--danger`, `--aim`).

**Answered A by the engineer:** leave the chart and sidebar variables out; the page has no chart and no sidebar. The texts below follow it.

### Settled in this design

- **D1. TypeScript 7.0.2, as the template; `paths` without `baseUrl`.** The template is the official structure (Requirement 1.2), and its TypeScript is 7. The `@/*` alias goes into `tsconfig.json` and `tsconfig.app.json` as `"paths": { "@/*": ["./src/*"] }`, without the `baseUrl` of shadcn/ui's guide (F4, F8.1).
- **D2. The template is written into an empty directory outside `src/ui/`** by `npx create-vite@9.4.0 <empty directory> --template react-ts --no-interactive --no-immediate --no-devtools`; the kept files are then copied into `src/ui/`. `src/ui/CLAUDE.md` is never in the target of the CLI (F3).
- **D3. assistant-ui by its manual installation:** `npm install @assistant-ui/react@0.15.38` and the `registries` entry of F7 in `components.json`. Not `npx assistant-ui init`, `add` or `setup` (F7).
- **D4. `src/ui/.npmrc` holds `save-exact=true`.** It is the one owner of "exact versions" (Requirement 2.1) for every install in `src/ui/`: the build's, the one `shadcn init` runs, and those of later stages' `shadcn add`. UI stage 1's design (D5) left this choice to stage 2.
- **D5. The mapping of the palette** is the theme file below: shadcn/ui's `--foreground` takes the palette's strongest text, `--text-strong`, so the page has two text levels, `--foreground` and `--muted-foreground`; the palette's `--accent`, the blue, becomes shadcn/ui's `--primary`, and shadcn/ui's `--accent`, a hover surface, takes the palette's `--bg-hover` (the same name, two meanings, as `--muted`). `--card` takes `--card`, `--popover` the elevated surface `--bg-elevated`, `--input` the `--border`. Ten values of the palette are used.
- **D6. `.dark` block removed, `@custom-variant dark` kept** (reading 1).
- **D7. No favicon file:** `index.html` gets `<link rel="icon" href="data:," />`, so the browser requests no `/favicon.ico` (Requirement 6.4) and logs no 404 (6.6). The template's `public/favicon.svg` is Vite's logo, demonstration content.
- **D8. The `Makefile`** gets `UI_DIR := src/ui`, a `.PHONY` line of its own, and an internal target `ui-installed` that `dev` and `build` depend on: it exits with 1 and says to run `make ui-setup` when `src/ui/node_modules/` is missing (Requirement 8.4). Every recipe calls npm with `--prefix $(UI_DIR)`, as crew-sdk-chat-lab's `Makefile` does.
- **D9. The dev server's address** is set in `vite.config.ts`, `server`, and nowhere else (Requirement 7.3). `vite preview`, kept from the template, takes `server.host` and `server.strictPort` by default, so it too listens on `127.0.0.1` only.
- **D10. The check of assistant-ui leaves no file** (V8): a temporary module and a temporary import in `src/main.tsx`, removed after the check, with `src/main.tsx` compared by checksum.
- **D11. The package is named `novaops-rag-ui`.**
- **D12. The page centres its heading** on the full height of the window.

## The files

### What happens to each file of the template (Requirement 1.2)

| Template file | In `src/ui/` | Why |
| --- | --- | --- |
| `index.html` | changed | title "NovaOps RAG" (6.2); the favicon of D7 |
| `package.json` | changed | name (D11); exact versions (2.1); no `lint` script, no `oxlint` (1.7); the packages of F1 |
| `vite.config.ts` | changed | Tailwind's plugin and the `@` alias (3.1, 3.2); the dev server (7) |
| `tsconfig.json`, `tsconfig.app.json` | changed | the `@/*` alias without `baseUrl` (D1) |
| `tsconfig.node.json` | kept | |
| `src/main.tsx` | kept | |
| `src/App.tsx` | changed | the page (6.1) |
| `src/index.css` | changed | the CSS entry point (4.6) |
| `src/App.css`, `src/assets/`, `public/` | not copied | demonstration content (1.3) |
| `README.md` | not copied | template text (1.3); decision `docs-place` |
| `.gitignore` | not copied | the root `.gitignore` owns the ignore rules (9.2) |
| `.oxlintrc.json` | not copied | decision `linter` (1.7) |

Added: `.npmrc` (D4), `package-lock.json` (2.2), `components.json` and `src/lib/utils.ts` (written by `shadcn init`), `src/intellij-light-theme.css` (4.1).

### `src/ui/package.json` (expected after the build)

```json
{
  "name": "novaops-rag-ui",
  "private": true,
  "version": "0.0.0",
  "type": "module",
  "scripts": {
    "dev": "vite",
    "build": "tsc -b && vite build",
    "preview": "vite preview"
  },
  "dependencies": {
    "@assistant-ui/react": "0.15.38",
    "@tailwindcss/vite": "4.3.5",
    "react": "19.3.1",
    "react-dom": "19.3.1",
    "tailwindcss": "4.3.5"
  },
  "devDependencies": {
    "@types/node": "26.6.11",
    "@types/react": "19.3.3",
    "@types/react-dom": "19.3.0",
    "@vitejs/plugin-react": "6.3.1",
    "typescript": "7.0.2",
    "vite": "8.4.1"
  }
}
```

The packages that `shadcn init` installs join `dependencies` or `devDependencies` where init puts them, each at an exact version (D4). `tailwindcss` and `@tailwindcss/vite` go into `dependencies`, as shadcn/ui's guide installs them (`add tailwindcss @tailwindcss/vite`).

### `src/ui/.npmrc` (new)

```ini
save-exact=true
```

### `src/ui/index.html` (two lines change)

The template's `<title>` becomes `<title>NovaOps RAG</title>`, and its icon link becomes `<link rel="icon" href="data:," />`. The rest of the file stays as the template writes it.

### `src/ui/vite.config.ts`

```ts
import path from 'path'
import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react(), tailwindcss()],
  resolve: {
    alias: {
      '@': path.resolve(__dirname, './src'),
    },
  },
  server: {
    host: '127.0.0.1',
    port: 5173,
    strictPort: true,
  },
})
```

The plugin and the alias are shadcn/ui's guide; `server` is Requirement 7. With `strictPort`, Vite exits with an error when the port is in use, instead of trying the next one.

### `src/ui/tsconfig.json` and `src/ui/tsconfig.app.json`

`tsconfig.json` gains a `compilerOptions` block beside `files` and `references`; `tsconfig.app.json` gains the same `paths` inside its `compilerOptions`. No `baseUrl` (D1).

```json
"compilerOptions": {
  "paths": {
    "@/*": ["./src/*"]
  }
}
```

### `src/ui/components.json` (written by `shadcn init`; one block added)

init writes it; the build adds the `registries` block of F7 and changes nothing else. Expected shape with Radix (decision `component-base`, answer A; the style name that init writes for Radix is recorded, not chosen):

```json
{
  "$schema": "https://ui.shadcn.com/schema.json",
  "style": "<the Radix style init writes>",
  "rsc": false,
  "tsx": true,
  "tailwind": {
    "config": "",
    "css": "src/index.css",
    "baseColor": "<as init writes it>",
    "cssVariables": true,
    "prefix": ""
  },
  "iconLibrary": "lucide",
  "aliases": {
    "components": "@/components",
    "utils": "@/lib/utils",
    "ui": "@/components/ui",
    "lib": "@/lib",
    "hooks": "@/hooks"
  },
  "registries": {
    "@assistant-ui": "https://r.assistant-ui.com/styles/{style}/{name}.json"
  }
}
```

The two `<…>` values are what init writes; the report quotes the file as it is. `baseColor` decides only init's default colours, which the theme replaces.

### `src/ui/src/intellij-light-theme.css` (new; Requirement 4)

```css
/*
 * IntelliJ Light: the colours of the page.
 *
 * Source: the intellij-light palette of Kiro Crew,
 * https://github.com/kirodotdev/KiroCrew/blob/d8aee993243489b4cbfb5fa4b91151dfbf39d7d3/website/src/styles/theme-palettes.css#L627-L651
 * Licence: Apache-2.0. Copyright Amazon.com, Inc. or its affiliates.
 * Only colour values were taken. The variables are those of shadcn/ui, which
 * assistant-ui's components use; each line names the palette property its value comes from.
 */
:root {
  color-scheme: light;              /* color-scheme */
  --background: #eff0f2;            /* --bg */
  --foreground: #2b2d30;            /* --text-strong */
  --card: #f7f8fa;                  /* --card */
  --card-foreground: #2b2d30;       /* --card-fg */
  --popover: #f7f8fa;               /* --bg-elevated */
  --popover-foreground: #2b2d30;    /* --text-strong */
  --primary: #5a8fd4;               /* --accent */
  --primary-foreground: #000;       /* --accent-fg */
  --secondary: #e5e7ea;             /* --bg-accent */
  --secondary-foreground: #2b2d30;  /* --text-strong */
  --muted: #e5e7ea;                 /* --bg-accent */
  --muted-foreground: #5e626b;      /* --muted */
  --accent: #dcdee2;                /* --bg-hover */
  --accent-foreground: #2b2d30;     /* --text-strong */
  --destructive: #db3b3b;           /* --danger */
  --border: #c8cad0;                /* --border */
  --input: #c8cad0;                 /* --border */
  --ring: #5a8fd4;                  /* --ring */
}
```

Each value is written as the palette writes it (4.2). The palette properties used: `--bg`, `--text-strong`, `--card`, `--card-fg`, `--bg-elevated`, `--accent`, `--accent-fg`, `--bg-accent`, `--muted`, `--bg-hover`, `--danger`, `--border`, `--ring` and `color-scheme`; none of its diff, JSON, shadow, state or `--text` values (4.4).

### `src/ui/src/index.css` (the CSS entry point)

Before init it holds only `@import "tailwindcss";` (F5). init then writes its imports, variables and layers (F6). The build edits what init wrote, by these rules:

- **Kept:** `@import "tailwindcss";`, init's other imports (`tw-animate-css`, `shadcn/tailwind.css`), `@custom-variant dark (&:is(.dark *));` (D6), the `@theme inline` lines of the variables of the theme file and of the radii, `--radius` in `:root`, and the `@layer base` block.
- **Added:** `@import "./intellij-light-theme.css";`, after the last import.
- **Removed:** every colour line of init's `:root` (the theme file defines them); the `.dark` block (4.7); the chart and sidebar variables and their `@theme inline` lines (decision `unmapped-variables`, answer A); any font family or font import (4.8).

Expected result:

```css
@import "tailwindcss";
@import "tw-animate-css";
@import "shadcn/tailwind.css";
@import "./intellij-light-theme.css";

@custom-variant dark (&:is(.dark *));

@theme inline {
  --radius-sm: calc(var(--radius) * 0.6);
  --radius-md: calc(var(--radius) * 0.8);
  --radius-lg: var(--radius);
  --radius-xl: calc(var(--radius) * 1.4);
  --radius-2xl: calc(var(--radius) * 1.8);
  --radius-3xl: calc(var(--radius) * 2.2);
  --radius-4xl: calc(var(--radius) * 2.6);
  --color-background: var(--background);
  --color-foreground: var(--foreground);
  --color-card: var(--card);
  --color-card-foreground: var(--card-foreground);
  --color-popover: var(--popover);
  --color-popover-foreground: var(--popover-foreground);
  --color-primary: var(--primary);
  --color-primary-foreground: var(--primary-foreground);
  --color-secondary: var(--secondary);
  --color-secondary-foreground: var(--secondary-foreground);
  --color-muted: var(--muted);
  --color-muted-foreground: var(--muted-foreground);
  --color-accent: var(--accent);
  --color-accent-foreground: var(--accent-foreground);
  --color-destructive: var(--destructive);
  --color-border: var(--border);
  --color-input: var(--input);
  --color-ring: var(--ring);
}

:root {
  --radius: 0.625rem;
}

@layer base {
  * {
    @apply border-border outline-ring/50;
  }
  body {
    @apply bg-background text-foreground;
  }
}
```

Where init writes it differently (other imports, other radii), the rules above decide, and the report quotes the file.

### `src/ui/src/App.tsx`

```tsx
function App() {
  return (
    <main className="flex min-h-svh items-center justify-center">
      <h1 className="text-3xl font-semibold text-foreground">NovaOps RAG</h1>
    </main>
  )
}

export default App
```

The body takes `bg-background` and `text-foreground` from the base layer; the heading uses `text-foreground` (3.4). No colour class of Tailwind's palette (3.5).

### `src/ui/src/main.tsx` and `src/ui/src/lib/utils.ts`

`main.tsx` stays as the template writes it: it imports `./index.css` and renders `App` in `StrictMode`. `lib/utils.ts` stays as init writes it: the `cn` helper.

### `Makefile` (lines added only)

Three lines join the header comment, after `make weaviate-down`:

```make
#   make ui-setup        install the web page's packages from src/ui/package-lock.json
#   make dev             start the web page at http://127.0.0.1:5173
#   make build           type-check the web page and build it into src/ui/dist/
```

At the end of the file:

```make

# The web page in src/ui/. Only ui-setup installs packages; dev and build stop when they are missing.
UI_DIR := src/ui

.PHONY: ui-setup ui-installed dev build

ui-setup:
	npm --prefix $(UI_DIR) ci

ui-installed:
	@test -d $(UI_DIR)/node_modules || { echo "The web page's packages are not installed: run make ui-setup." >&2; exit 1; }

dev: ui-installed
	npm --prefix $(UI_DIR) run dev

build: ui-installed
	npm --prefix $(UI_DIR) run build
```

### `README.md`, "Development" (decision `docs-place` A)

The prerequisites line, today "Prerequisites: uv, make, curl, and Docker with Compose v2, its daemon running.", gains one sentence:

> The web page in `src/ui/` needs Node.js 22.12 or later, with the npm it ships; it was checked with Node.js 26.0.0 and npm 11.12.1.

Three rows follow the row of `make weaviate-down` in the table:

```markdown
| Install the web page's packages from `src/ui/package-lock.json`; run it again when the lockfile changes | `make ui-setup` |
| Start the web page at `http://127.0.0.1:5173`; it needs no Python, no Weaviate and no key, and stops when the port is taken | `make dev` |
| Type-check the web page and build it into `src/ui/dist/` | `make build` |
```

Nothing else in `README.md` changes. Its status line "Not decided: … a user interface over `uv run query`." is reported to the engineer, with a proposed wording, and not changed (Requirement 10.4).

### `docs/PROJECT_MAP.md`

The tree: `src/ui/` and `docs/ui-stages/` become

```text
│   ├── ui/
│   │   ├── CLAUDE.md
│   │   ├── .npmrc
│   │   ├── package.json
│   │   ├── package-lock.json
│   │   ├── components.json
│   │   ├── index.html
│   │   ├── vite.config.ts
│   │   ├── tsconfig.json
│   │   ├── tsconfig.app.json
│   │   ├── tsconfig.node.json
│   │   └── src/
│   │       ├── main.tsx
│   │       ├── App.tsx
│   │       ├── index.css
│   │       ├── intellij-light-theme.css
│   │       └── lib/
│   │           └── utils.ts
```

```text
│   └── ui-stages/
│       ├── ui-stage-1-repository-preparation.md
│       └── ui-stage-2-frontend-foundation.md
```

The table: the row of `src/ui/` is replaced, and rows are added after the row of `src/ui/CLAUDE.md`:

```markdown
| `src/ui/` | The frontend, an npm project of its own: Vite, React, TypeScript, Tailwind CSS 4, the shadcn/ui infrastructure and `@assistant-ui/react`; today an empty page titled "NovaOps RAG" | The web page over the query pipeline, built in the UI stages; `make ui-setup`, `make dev` and `make build` work on it |
| `src/ui/package.json`, `package-lock.json`, `.npmrc` | The page's packages at exact versions, their resolution, and `save-exact=true`, which keeps every install exact | `make ui-setup` installs from the lockfile with `npm ci` |
| `src/ui/index.html`, `vite.config.ts`, `tsconfig.json`, `tsconfig.app.json`, `tsconfig.node.json` | The page's HTML with its title; the Vite configuration with Tailwind's plugin, the `@` alias and the dev server's address, `127.0.0.1:5173`, strict port; the TypeScript configuration | From Vite's `react-ts` template; the one place of the dev server's address |
| `src/ui/components.json` | The shadcn/ui configuration: style, CSS file, aliases, and the `@assistant-ui` registry | Read by the shadcn/ui CLI when a stage adds a component |
| `src/ui/src/main.tsx`, `App.tsx` | The entry module and the page | What the browser runs |
| `src/ui/src/index.css` | The CSS entry point: Tailwind CSS, the animations, shadcn/ui's CSS, the theme, the mapping of the variables to Tailwind's colours | Imported by `main.tsx` |
| `src/ui/src/intellij-light-theme.css` | The page's colours: values of the `intellij-light` palette of Kiro Crew at revision `d8aee993243489b4cbfb5fa4b91151dfbf39d7d3` (Apache-2.0), mapped to shadcn/ui's variables | The one owner of the page's colour values |
| `src/ui/src/lib/utils.ts` | `cn`, the class-merging helper of shadcn/ui | Used by the components that later stages add |
```

The row of the `Makefile` gains, at the end of "Holds": "; and the frontend's `ui-setup`, `dev` and `build`, which work on the npm project in `src/ui/`", and at the end of "Purpose": "; install, run and build the web page". The row of `docs/ui-stages/` stays as it is: it already describes both files.

## The order of the build

1. **Before:** record `git status`, the SHA-256 of `src/ui/CLAUDE.md`, the result line of `uv run pytest`, and `node --version` and `npm --version`; stop if Node.js is below 22.12.
2. **The template:** D2 into an empty directory; copy the kept files of the table into `src/ui/`; check the SHA-256 of `src/ui/CLAUDE.md`.
3. **The project:** write `.npmrc`; edit `package.json` (name, exact versions of F1, no `lint`, no `oxlint`); edit `index.html`; write `App.tsx`.
4. **Tailwind and the alias:** `npm --prefix src/ui install tailwindcss@4.3.5 @tailwindcss/vite@4.3.5`; `src/index.css` becomes `@import "tailwindcss";`; write `vite.config.ts` and the `paths` of both `tsconfig` files.
5. **shadcn/ui:** `npx shadcn@4.24.1 init --cwd src/ui --template vite --base radix --preset nova --yes --no-monorepo` (`nova` is the preset of `--defaults`). Record the `package.json` diff, `components.json`, `src/lib/utils.ts` and `src/index.css` as init wrote them. Keep what init installed, apart from a font package, which is removed (decision `init-extras`, answer A; Requirement 4.8).
6. **The theme:** write `src/intellij-light-theme.css`; edit `src/index.css` by the rules above.
7. **assistant-ui:** `npm --prefix src/ui install @assistant-ui/react@0.15.38`; add the `registries` block to `components.json`.
8. **The commands and the documents:** the `Makefile`, `README.md`, `docs/PROJECT_MAP.md`.
9. **The checks** of the verification plan, V1 to V14, in order; then the engineer's browser check, V15.

## Verification plan

Every check runs from the repository root, with absolute or repository paths, no `cd`, as the global shell rules ask. "SHA-256" is `shasum -a 256 <file>`.

| Check | What it runs | Pass | Requirements, Done when |
| --- | --- | --- | --- |
| V1 | list the project's files, outside `node_modules/` and `dist/`; SHA-256 of `src/ui/CLAUDE.md` | the files of "The files"; the checksum of step 1 | 1, DW1 |
| V2 | quote `package.json`; `npm --prefix src/ui ls --all`; list the distinct `engines.node` of `package-lock.json`; list init's packages | no range; exit 0; every engine takes 22.12.0; each package with its reason | 2, 5.1, DW2 |
| V3 | SHA-256 of `package.json` and `package-lock.json`; `make ui-setup`; SHA-256 again | exit 0; both checksums equal | 2.2, 8.1, DW3 |
| V4 | `make build`; then a type error put into `App.tsx` by hand, `make build`, the error removed, `App.tsx` compared by SHA-256 | exit 0; then non-zero; then the checksum before the error | 8.3, DW9 |
| V5 | delete `src/ui/node_modules/` (alone, literal path); `make dev`; `make build`; check that `src/ui/node_modules/` is still missing; then V3 again | both exit 1 with "run make ui-setup"; nothing installed | 8.4 |
| V6 | `make dev` in the background; `lsof -nP -iTCP:5173 -sTCP:LISTEN`; `curl -s http://127.0.0.1:5173/`; a second `make dev`; `lsof` on `8080` and `50051` | listens on `127.0.0.1:5173` only; the HTML holds `<title>NovaOps RAG</title>`; the second exits non-zero, naming port 5173; Weaviate's state recorded | 7, 8.2, DW4 |
| V7 | `grep` for colour literals (`#` hex, `rgb(`, `hsl(`, `oklch(`, and named colours such as `white`, `black`, `red`) in `src/ui/index.html` and `src/ui/src/` outside the theme file; `grep` for Tailwind palette colour classes in `src/ui/src/`; `grep -i` for `#eff0f2` and `.text-foreground` in `src/ui/dist/assets/*.css` | none; none; both found | 3.4, 3.5, 4.1, 4.2, DW6, DW7 |
| V8 | write `src/ui/src/assistant-ui-check.ts`, one line, `export { AssistantRuntimeProvider } from '@assistant-ui/react'` (a re-export, so the template's `noUnusedLocals` does not reject it), and add `import './assistant-ui-check'` to `main.tsx`; `make build`; compare the "modules transformed" count with V4's; delete the module and the import; compare `main.tsx` by SHA-256; `make build` | exit 0 with more modules transformed; then the checksum of step 3 and exit 0 | 5.3, DW8 |
| V9 | `grep` in `src/ui/src/` for `AssistantRuntimeProvider`, `Runtime`, `Thread`, `Composer`; quote `components.json` | none; the `registries` block of F7 | 5.2, 5.4, DW8, DW15 |
| V10 | `grep -i` for `kiro` and `crew` in `src/ui/` outside `node_modules/` and `dist/`, and in `package-lock.json`; `grep` for `vendor` in the `Makefile` and `src/ui/`; `grep` for `../` paths in the configuration | only the theme file's comment, and `CLAUDE.md`'s `.kiro/steering/` path; no vendoring; no path outside `src/ui/` | 2.8, 4.9, DW10 |
| V11 | `grep` in `src/ui/index.html` and `src/ui/src/` for `fetch`, `XMLHttpRequest`, `WebSocket`, `EventSource`, `sendBeacon`, `http://`, `https://`; `grep` in `package.json` for the keys `"ai":`, `"@ai-sdk/`, `openai`, `@anthropic-ai/`, `eventsource-parser`, `react-markdown`, `remark-gfm`, router and state packages | only the theme file's source URL; none | 2.5, 5.5, 6.4, 6.5, DW11, DW15 |
| V12 | `git status --short`; `git diff --stat`; `git diff Makefile`; `git check-ignore -v` on `src/ui/node_modules`, `src/ui/dist`, `src/ui/node_modules/.tmp/tsconfig.app.tsbuildinfo`; `git check-ignore` on the sources | only the change set of 11.1, the earlier untracked files apart; the `Makefile` diff adds lines only; generated files ignored; sources not ignored | 8.6, 9, 11, DW13 |
| V13 | `uv run pytest` | the result line of step 1 | 11.4, DW12 |
| V14 | quote the new rows and lines of `README.md`, `docs/PROJECT_MAP.md` and the `Makefile` | as written above | 10, DW14 |
| V15 | **the engineer, in their own browser,** with `make dev` running (Requirement 12.2): the tab title and the one heading "NovaOps RAG"; the computed background of the page, `rgb(239, 240, 242)`, and of the heading's colour, `rgb(43, 45, 48)`; a console with no error; every request in the network panel to `127.0.0.1:5173` | the engineer reports each; the report records the answers | 4.10, 6.1 to 6.4, 6.6, DW5, DW6, DW11 |

After V15 the build stops the dev server.

## Error handling: where the build stops

The build stops, reports and waits for the engineer when:

- Node.js is below 22.12 or npm is missing (Requirement 11.3);
- an install reports a peer conflict (`ERESOLVE`) or `npm ls --all` fails: no `--force`, no `--legacy-peer-deps` (2.3);
- `shadcn init` asks a question, fails, or rejects the `@/*` alias without `baseUrl` (F8.1, F8.5). The engineer may then run the same command in a terminal, with the answers of this design: base Radix, preset `nova`, no monorepo;
- `shadcn init` installs a package that F1 does not expect and that is not a font package (2.6);
- a tool fails on TypeScript 7 (F8.2), or the check of V8 fails. The way out, TypeScript 6 through `@typescript/typescript6` as assistant-ui's example does, changes a version of this design and needs the engineer's word;
- a check of the verification plan fails for a reason that the design does not cover.

A generated file that `.gitignore` does not ignore is not a stop: Requirement 9.3 adds its pattern.

## Cost

No model call and no paid service. The packages and the two command-line tools come from the public npm registry, free of charge. The size of `src/ui/node_modules/` is reported after V3; it is not estimated here.
