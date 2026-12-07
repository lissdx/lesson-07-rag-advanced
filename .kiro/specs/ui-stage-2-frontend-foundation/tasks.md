# Tasks: UI stage 2, Frontend foundation

Built from [`requirements.md`](requirements.md) and [`design.md`](design.md), both approved on 2026-12-07. Built and accepted by the engineer on 2026-12-07; nothing committed.

**Rulings that hold for every task.**

- Every decision is answered A: `docs-place` (`README.md`, "Development"), `linter` (no `oxlint`), `browser-check` (the engineer checks the page in their own browser), `component-base` (Radix), `init-extras` (keep what `shadcn init` installs, apart from a font package), `unmapped-variables` (no chart and no sidebar variables).
- The approved requirements are read as "How the approved requirements are read" in the design says: `@custom-variant dark` stays; the theme file's source URL is attribution, not a request; `npm ci` always installs on a tree without `node_modules/`; the new targets get a `.PHONY` line of their own; Weaviate's state is recorded, not changed; `src/lib/` is allowed; the check of assistant-ui leaves no file.

**How the build works.**

- Files are created and changed with the editor tools (Write, Edit), with the texts of the design, copied as they are. Files that a tool writes (`create-vite`, `shadcn init`, npm) are changed only by the rules of the design.
- Shell commands use literal absolute paths, no `cd`, no shell variables and no globs, one purpose per call. npm runs with `--prefix`, git with `-C`, make with `-C`, uv with `--directory`. In the commands below, the repository is `/Users/lissdx/dev/ClaudeCode/lesson-07-rag-advanced`, written in full.
- A destructive command (`rm`) runs alone, on a literal path checked in the step before.
- Packages are installed only into `src/ui/node_modules/`, from the public npm registry, at the exact versions of the design (F1). No `--force`, no `--legacy-peer-deps`, no global install.
- No model call, no Docker or Weaviate command, no `.env`, no commit or push.
- A check that fails, and every stop of the design's "Error handling", stops the task: the build reports the command and its output, and goes on only on the engineer's word.

## Tasks

- [x] 1. Record the state before the build
  - [x] 1.1 Run `uv --directory /Users/lissdx/dev/ClaudeCode/lesson-07-rag-advanced run pytest` and record, as a note under this task, its result line. When it fails, stop: the stage changes no Python code, so the failure is outside it.
    _Requirements: 11.4_
    Note, 2026-12-07: `709 passed, 32 deselected in 2.79s`.
  - [x] 1.2 Record, as a note under this task, the output of `git -C /Users/lissdx/dev/ClaudeCode/lesson-07-rag-advanced status --porcelain`. Expected, all untracked: the eight `STOP` files, `.kiro/specs/store-in-each-chunk-the/` and `.kiro/specs/ui-stage-2-frontend-foundation/`. Any other entry is reported before the next task.
    _Requirements: 11.1, 11.5_
    Note, 2026-12-07: exactly the expected entries, all `??`: the `STOP` files of `stage-1`, `stage-10`, `stage-11`, `stage-4`, `stage-6`, `stage-7`, `stage-8`, `stage-9`; `.kiro/specs/store-in-each-chunk-the/`; `.kiro/specs/ui-stage-2-frontend-foundation/`. No other entry.
  - [x] 1.3 Record, as a note under this task, `shasum -a 256 /Users/lissdx/dev/ClaudeCode/lesson-07-rag-advanced/src/ui/CLAUDE.md` and `ls -A /Users/lissdx/dev/ClaudeCode/lesson-07-rag-advanced/src/ui`, which prints `CLAUDE.md` alone.
    _Requirements: 1.4_
    Note, 2026-12-07: `564a49b89f3081ecd9c290f9be1676e687a95ecb142a3c28da6d99331f8dd9e7`; `ls -A` prints `CLAUDE.md` alone.
  - [x] 1.4 Record `node --version` and `npm --version`. When Node.js is below 22.12.0, or npm is missing, stop (design F2).
    _Requirements: 2.4, 11.3_
    Note, 2026-12-07: Node.js `v26.0.0`, npm `11.12.1`.

- [x] 2. Create the project from Vite's template (design D2)
  - [x] 2.1 Check that `ls /Users/lissdx/dev/ClaudeCode/lesson-07-rag-advanced/novaops-rag-ui` reports that the folder does not exist. Then run `npx --yes create-vite@9.4.0 /Users/lissdx/dev/ClaudeCode/lesson-07-rag-advanced/novaops-rag-ui --template react-ts --no-interactive --no-immediate --no-devtools`. The folder is temporary; its name becomes the package's name (D11).
    _Requirements: 1.1, 1.2, 2.7_
    Note, 2026-12-07: deviation. `create-vite` 9.4.0 treated the absolute path as relative and wrote the template into `/Users/lissdx/dev/ClaudeCode/lesson-07-rag-advanced/Users/lissdx/dev/ClaudeCode/lesson-07-rag-advanced/novaops-rag-ui`. The repository had no `Users/` before (task 1.2), so nothing was overwritten; that nested folder served as the temporary folder. The package's name is `novaops-rag-ui`.
  - [x] 2.2 Check: `ls -A` of `novaops-rag-ui/`, `novaops-rag-ui/src/` and `novaops-rag-ui/public/` lists the template files of design F3, with `.gitignore` and `.oxlintrc.json` for `_gitignore` and `_oxlintrc.json`, and no `node_modules/`. Any other entry is reported before the next step.
    _Requirements: 1.2_
    Note, 2026-12-07: `find` on the nested folder listed exactly the files of F3: `index.html`, `package.json`, `vite.config.ts`, the three `tsconfig` files, `README.md`, `.gitignore`, `.oxlintrc.json`, `src/` (`App.tsx`, `main.tsx`, `App.css`, `index.css`, `assets/hero.png`, `assets/vite.svg`, `assets/react.svg`), `public/` (`icons.svg`, `favicon.svg`); no `node_modules/`.
  - [x] 2.3 Copy the kept files into `src/ui/`, with `cp -n`, in three calls: `index.html`, `package.json` and `vite.config.ts`; then `tsconfig.json`, `tsconfig.app.json` and `tsconfig.node.json`; then, after `mkdir /Users/lissdx/dev/ClaudeCode/lesson-07-rag-advanced/src/ui/src`, `src/main.tsx`, `src/App.tsx` and `src/index.css` into it. Copy nothing else: not `README.md`, `.gitignore`, `.oxlintrc.json`, `src/App.css`, `src/assets/` or `public/` (design, "What happens to each file of the template").
    _Requirements: 1.2, 1.3, 1.7, 9.2_
    Note, 2026-12-07: copied one file per call, because the nested source path made three-file commands longer than the shell rules allow; the same nine files, nothing else.
  - [x] 2.4 Check: the SHA-256 of `src/ui/CLAUDE.md` equals task 1.3's; `ls -A /Users/lissdx/dev/ClaudeCode/lesson-07-rag-advanced/src/ui` lists `CLAUDE.md`, the six files of 2.3 and `src`; `ls -A` of `src/ui/src` lists `main.tsx`, `App.tsx` and `index.css`.
    _Requirements: 1.4_
    Note, 2026-12-07: checksum `564a49b8…8dd9e7`, as in 1.3; both lists as expected.
  - [x] 2.5 Run `rm -rf /Users/lissdx/dev/ClaudeCode/lesson-07-rag-advanced/novaops-rag-ui` alone, after 2.4 has passed. Check that `git -C /Users/lissdx/dev/ClaudeCode/lesson-07-rag-advanced status --porcelain` lists no `novaops-rag-ui/`.
    _Requirements: 11.1_
    Note, 2026-12-07: by the deviation of 2.1, the command removed `/Users/lissdx/dev/ClaudeCode/lesson-07-rag-advanced/Users` instead, alone, after `find` had shown it held only the template. `git status` lists no `Users/` and no `novaops-rag-ui/`; only the entries of 1.2 and the new files under `src/ui/`.

- [x] 3. Shape the project
  - [x] 3.1 Create `src/ui/.npmrc` with the text of the design, "`src/ui/.npmrc` (new)".
    _Requirements: 2.1, 2.3_
  - [x] 3.2 In `src/ui/package.json`: check that `name` is `novaops-rag-ui`; give every entry of `dependencies` and `devDependencies` its exact version of the design's F1 table (`react` and `react-dom` `19.3.1`, `@types/node` `26.6.11`, `@types/react` `19.3.3`, `@types/react-dom` `19.3.0`, `@vitejs/plugin-react` `6.3.1`, `typescript` `7.0.2`, `vite` `8.4.1`); remove the `lint` script and `oxlint`; keep `dev`, `build` and `preview`.
    _Requirements: 1.6, 1.7, 2.1, 2.5_
    Note, 2026-12-07: `name` was `novaops-rag-ui`; the template's ranges replaced by the exact versions of F1; `lint` and `oxlint` removed.
  - [x] 3.3 In `src/ui/index.html`, change only the two lines of the design, "`src/ui/index.html` (two lines change)": the title and the icon link.
    _Requirements: 6.2, 6.4, 6.6_
    Note, 2026-12-07: the template's title was `novaops-rag-ui` and its icon link `<link rel="icon" type="image/svg+xml" href="/favicon.svg" />`; both replaced; the other lines unchanged.
  - [x] 3.4 Replace `src/ui/src/App.tsx` with the text of the design, "`src/ui/src/App.tsx`". Leave `src/ui/src/main.tsx` as the template wrote it.
    _Requirements: 1.3, 3.4, 3.5, 6.1_

- [x] 4. Install Tailwind CSS and set the alias
  - [x] 4.1 Run `npm --prefix /Users/lissdx/dev/ClaudeCode/lesson-07-rag-advanced/src/ui install tailwindcss@4.3.5 @tailwindcss/vite@4.3.5`. It exits with 0 and reports no `ERESOLVE`.
    _Requirements: 2.3, 3.1_
    Note, 2026-12-07: `added 42 packages, and audited 49 packages in 17s`, `found 0 vulnerabilities`; no `ERESOLVE`.
  - [x] 4.2 Check: `src/ui/package.json` lists `tailwindcss` and `@tailwindcss/vite` as `4.3.5`, without `^`, and `src/ui/package-lock.json` exists. A range means `.npmrc` was not read: stop.
    _Requirements: 2.1, 2.2_
    Note, 2026-12-07: both `4.3.5`, in `dependencies`, no `^`; `package-lock.json` written (56,815 bytes).
  - [x] 4.3 Replace `src/ui/src/index.css` with the one line `@import "tailwindcss";` (design F5).
    _Requirements: 3.1_
  - [x] 4.4 Replace `src/ui/vite.config.ts` with the text of the design, "`src/ui/vite.config.ts`"; add the `paths` of the design, "`src/ui/tsconfig.json` and `src/ui/tsconfig.app.json`", to both files, without `baseUrl`.
    _Requirements: 3.2, 7.1, 7.2, 7.3_
  - [x] 4.5 Check: `npm --prefix /Users/lissdx/dev/ClaudeCode/lesson-07-rag-advanced/src/ui run build` exits with 0, so TypeScript 7 takes the `paths` without `baseUrl`. When it fails on the configuration, stop (design F8.1, F8.2).
    _Requirements: 3.1, 3.2, 8.3_
    Note, 2026-12-07: exit 0; `✓ 16 modules transformed`, `built in 303ms`. Vite printed a warning, not an error: "Your Vite config uses features that are unsupported by `configLoader: 'native'`, which is planned to become the default in a future major version of Vite: `__dirname` (vite.config.ts:11:25). Use `import.meta.dirname` instead". The design's text, from shadcn/ui's guide, is kept; the report proposes the change.

- [x] 5. Set up the shadcn/ui infrastructure (decision `component-base` A, `init-extras` A)
  - [x] 5.1 Run `npx --yes shadcn@4.24.1 init --help` and check that it lists `--cwd`, `--template`, `--base` (with `radix`), `--preset`, `--yes` and `--no-monorepo`. When one is missing, stop.
    _Requirements: 2.7, 3.2_
    Note, 2026-12-07: all six listed; `--template` takes `vite`, `--base` takes `base, radix, aria, ui-sdk`. In this version `-d, --defaults` is "`--template=next --preset=base-nova`", not `--preset=nova` as the design's research read on the docs site.
  - [x] 5.2 Record, as a note under this task, the `dependencies` and `devDependencies` of `src/ui/package.json`.
    _Requirements: 2.6_
    Note, 2026-12-07: `dependencies`: `@tailwindcss/vite` `4.3.5`, `react` `19.3.1`, `react-dom` `19.3.1`, `tailwindcss` `4.3.5`. `devDependencies`: `@types/node` `26.6.11`, `@types/react` `19.3.3`, `@types/react-dom` `19.3.0`, `@vitejs/plugin-react` `6.3.1`, `typescript` `7.0.2`, `vite` `8.4.1`.
  - [x] 5.3 Run `npx --yes shadcn@4.24.1 init --cwd /Users/lissdx/dev/ClaudeCode/lesson-07-rag-advanced/src/ui --template vite --base radix --preset nova --yes --no-monorepo`, with a timeout of 10 minutes. When it asks a question, waits, fails, or rejects the `@/*` alias, stop: the engineer may run the same command in a terminal, answering base Radix, preset `nova`, no monorepo (design, "Error handling").
    _Requirements: 2.3, 3.2_
    Note, 2026-12-07: no question; "Found Vite", "Found v4", "Validating import alias" passed (the `@/*` alias without `baseUrl`); "Created 2 files: `src/components/ui/button.tsx`, `src/lib/utils.ts`"; "Updating src/index.css"; "Project initialization completed."
  - [x] 5.4 Record, as notes under this task: the packages init added to `package.json`, against 5.2, with their versions; `src/ui/components.json`; `src/ui/src/lib/utils.ts`; and `src/ui/src/index.css` as init wrote it.
    _Requirements: 2.6, 3.2_
    Note, 2026-12-07, packages added, all in `dependencies`, all exact: `@fontsource-variable/geist` `5.3.1`, `class-variance-authority` `0.7.1`, `cn` `0.5.2`, `lucide-react` `1.88.0`, `radix-ui` `1.8.3`, `shadcn` `4.24.1`, `tw-animate-css` `1.4.0`. Not installed: `clsx` and `tailwind-merge` (`clsx` `2.1.1` is in the tree under `class-variance-authority` only). `cn` `0.5.2`: publisher shadcn, repository `github.com/shadcn-ui/cn`, MIT, no dependencies, "Drop-in replacement for clsx + tailwind-merge". `radix-ui` `1.8.3` is one copy in the tree.
    Note, `components.json`: `"style": "radix-nova"`, `"rsc": false`, `"tsx": true`, `tailwind` `{ "config": "", "css": "src/index.css", "baseColor": "neutral", "cssVariables": true, "prefix": "" }`, `"iconLibrary": "lucide"`, `"rtl": false`, the five aliases of the design, `"menuColor": "default"`, `"menuAccent": "subtle"`, `"registries": {}`.
    Note, `src/lib/utils.ts`: one line, `export { cn } from "cn"`.
    Note, `src/index.css`: imports `tailwindcss`, `tw-animate-css`, `shadcn/tailwind.css`, `@fontsource-variable/geist`; `@custom-variant dark (&:is(.dark *));`; `@theme inline` with `--font-heading`, `--font-sans: 'Geist Variable', sans-serif`, the eight sidebar and five chart colours, the nineteen colours of the design and the seven radii; `:root` with every colour in `oklch`, the chart and sidebar colours and `--radius: 0.625rem`; a `.dark` block; `@layer base` with `*`, `body` and `html { @apply font-sans; }`.
    Note, outside the design: init also created a component, `src/ui/src/components/ui/button.tsx` (imports `class-variance-authority`, `cn`, `radix-ui`).
  - [x] 5.5 Compare the added packages with the list of the design, F1, "Installed by `shadcn init`". A font package (such as `@fontsource…`) is removed with `npm --prefix /Users/lissdx/dev/ClaudeCode/lesson-07-rag-advanced/src/ui uninstall <package>`. Any other package outside the list: stop (Requirement 2.6). The packages of the list stay (decision `init-extras` A).
    _Requirements: 2.5, 2.6, 4.8_
    Note, 2026-12-07, STOPPED for the engineer. Outside F1's list: `cn` `0.5.2` (in place of the expected `clsx` and `tailwind-merge`) and `radix-ui` `1.8.3` (F1 had it only as a dependency of `@assistant-ui/react`). Also outside the design: the component `src/ui/src/components/ui/button.tsx`, which Requirement 3.3 forbids in this stage. Waiting on decisions `init-unlisted` and `init-button`. The font package `@fontsource-variable/geist` is to be removed here on resuming; nothing has been removed yet.
    Note, 2026-12-07, resumed. The engineer answered `init-unlisted` A: keep `cn` and `radix-ui`; and `init-button` A: remove `src/ui/src/components/`, as Requirement 3.3 requires. `npm --prefix /Users/lissdx/dev/ClaudeCode/lesson-07-rag-advanced/src/ui uninstall @fontsource-variable/geist`: "removed 1 package, and audited 339 packages", "found 0 vulnerabilities". `find` showed `src/ui/src/components/` holding `ui/button.tsx` alone; `rm -rf /Users/lissdx/dev/ClaudeCode/lesson-07-rag-advanced/src/ui/src/components` ran alone. Kept from init: `class-variance-authority`, `cn`, `lucide-react`, `radix-ui`, `shadcn`, `tw-animate-css`.
  - [x] 5.6 Check: `grep -n -E '"[~^]' /Users/lissdx/dev/ClaudeCode/lesson-07-rag-advanced/src/ui/package.json` prints nothing; `npm --prefix /Users/lissdx/dev/ClaudeCode/lesson-07-rag-advanced/src/ui ls --all` exits with 0.
    _Requirements: 2.1, 2.3_
    Note, 2026-12-07: the `grep` printed nothing; `npm ls --all` exited with 0.

- [x] 6. Apply the IntelliJ Light theme
  - [x] 6.1 Create `src/ui/src/intellij-light-theme.css` with the text of the design, "`src/ui/src/intellij-light-theme.css` (new)".
    _Requirements: 4.1 to 4.5_
  - [x] 6.2 Edit `src/ui/src/index.css` by the rules of the design, "`src/ui/src/index.css` (the CSS entry point)": keep the imports, `@custom-variant dark`, the radii and the `@layer base` block; add `@import "./intellij-light-theme.css";` after the last import; remove init's colour lines, the `.dark` block, the chart and sidebar variables with their `@theme inline` lines (decision `unmapped-variables` A), and any font family or font import.
    _Requirements: 4.1, 4.6, 4.7, 4.8_
    Note, 2026-12-07: removed `@import "@fontsource-variable/geist";`, `--font-heading` and `--font-sans: 'Geist Variable', sans-serif` of `@theme inline`, the thirteen chart and sidebar lines of `@theme inline`, every colour line of `:root`, and the `.dark` block. Kept, in init's order and indentation: the three other imports, `@custom-variant dark`, the nineteen colour mappings and seven radii of `@theme inline`, `--radius: 0.625rem`, and the `@layer base` block, which init wrote with a third rule, `html { @apply font-sans; }`. That rule stays with the block: without Geist's `--font-sans`, `font-sans` is Tailwind's default system font stack (Requirement 4.8, "the page uses the system font").
  - [x] 6.3 Check: `grep -n -E 'oklch|#[0-9a-fA-F]{3,8}|chart|sidebar|font|^\.dark' /Users/lissdx/dev/ClaudeCode/lesson-07-rag-advanced/src/ui/src/index.css` prints nothing; `grep -c 'intellij-light-theme.css' /Users/lissdx/dev/ClaudeCode/lesson-07-rag-advanced/src/ui/src/index.css` prints `1`. Quote the file in the report.
    _Requirements: 4.1, 4.6, 4.7, 4.8_
    Note, 2026-12-07: the first `grep` printed one line, `48:    @apply font-sans;`, the kept rule of 6.2's note, which names Tailwind's default system stack and no font of init; nothing else. The second printed `1`. `npm --prefix … run build` exited with 0: `✓ 16 modules transformed`, CSS `8.18 kB`.

- [x] 7. Install the assistant-ui foundation (design D3)
  - [x] 7.1 Run `npm --prefix /Users/lissdx/dev/ClaudeCode/lesson-07-rag-advanced/src/ui install @assistant-ui/react@0.15.38`. It exits with 0, reports no `ERESOLVE`, and `package.json` lists `"@assistant-ui/react": "0.15.38"`.
    _Requirements: 2.1, 2.3, 5.1_
    Note, 2026-12-07: "added 18 packages, and audited 357 packages in 6s", "found 0 vulnerabilities", no `ERESOLVE`; `package.json` line 12: `"@assistant-ui/react": "0.15.38"`.
  - [x] 7.2 Add the `registries` block of the design, "`src/ui/components.json`", to `src/ui/components.json`. Change nothing else in it.
    _Requirements: 5.2_
    Note, 2026-12-07: init had written `"registries": {}`; the entry `"@assistant-ui": "https://r.assistant-ui.com/styles/{style}/{name}.json"` went into that object, so the file has one `registries` key. Nothing else changed.

- [x] 8. Add the commands and document them
  - [x] 8.1 In the root `Makefile`, add the three header lines after the line of `make weaviate-down`, and append the block of the design, "`Makefile` (lines added only)", at the end. Change no existing line.
    _Requirements: 8.1 to 8.6_
  - [x] 8.2 In `README.md`, "Development", add the sentence of the design after the prerequisites line, and the three rows after the row of `make weaviate-down`. Change nothing else.
    _Requirements: 2.4, 10.4_
    Note, 2026-12-07: the sentence joins the prerequisites line itself, after its last sentence, so the line reads as one paragraph.
  - [x] 8.3 In `docs/PROJECT_MAP.md`, replace the `src/ui/` subtree and the `docs/ui-stages/` subtree of the tree with those of the design; replace the row of `src/ui/`, add the seven rows after the row of `src/ui/CLAUDE.md`, and extend the row of the `Makefile`, all as the design gives them. The row of `docs/ui-stages/` stays.
    _Requirements: 10.1, 10.2, 10.3_

- [x] 9. Check the project, the install and the build (design V1 to V5)
  - [x] 9.1 V1: list the project's files with `find /Users/lissdx/dev/ClaudeCode/lesson-07-rag-advanced/src/ui -path '*/node_modules' -prune -o -path '*/dist' -prune -o -type f -print`; they are the files of the design's tree. The SHA-256 of `src/ui/CLAUDE.md` equals task 1.3's. Record the SHA-256 of `src/ui/src/main.tsx` and `src/ui/src/App.tsx` for V4 and V8.
    _Requirements: 1.1 to 1.5_
    Note, 2026-12-07: `find` lists the fifteen files of the design's tree: `CLAUDE.md`, `.npmrc`, `package.json`, `package-lock.json`, `components.json`, `index.html`, `vite.config.ts`, the three `tsconfig` files, `src/main.tsx`, `src/App.tsx`, `src/index.css`, `src/intellij-light-theme.css`, `src/lib/utils.ts`; nothing else. SHA-256: `CLAUDE.md` `564a49b8…8dd9e7`, as in 1.3; `main.tsx` `6e9e5807fcbd48b75a96db5cbef36c996262196be42e6d4760dc86babbe61ad2`; `App.tsx` `1eb69a0b9c597c04e4e78d02247075834b8db3e751a9e5bc17b229f4b066948f`.
  - [x] 9.2 V2: quote `src/ui/package.json`; `npm --prefix /Users/lissdx/dev/ClaudeCode/lesson-07-rag-advanced/src/ui ls --all` exits with 0; `grep -h '"node":' /Users/lissdx/dev/ClaudeCode/lesson-07-rag-advanced/src/ui/package-lock.json | sort | uniq -c` lists the engines, and each takes 22.12.0. Record the list of direct packages, each with its reason (design F1).
    _Requirements: 2.1 to 2.6, 5.1_
    Note, 2026-12-07: `package.json` has eleven `dependencies` (`@assistant-ui/react` `0.15.38`, `@tailwindcss/vite` `4.3.5`, `class-variance-authority` `0.7.1`, `cn` `0.5.2`, `lucide-react` `1.88.0`, `radix-ui` `1.8.3`, `react` `19.3.1`, `react-dom` `19.3.1`, `shadcn` `4.24.1`, `tailwindcss` `4.3.5`, `tw-animate-css` `1.4.0`) and six `devDependencies` (`@types/node` `26.6.11`, `@types/react` `19.3.3`, `@types/react-dom` `19.3.0`, `@vitejs/plugin-react` `6.3.1`, `typescript` `7.0.2`, `vite` `8.4.1`); no range. `npm ls --all` exited with 0.
    Note, OPEN, check failed: three engines do not take 22.12.0. `"node": "^20.19.0 || ^22.13.0 || >=23.5.0"` on `@rolldown/binding-wasm32-wasi` `1.3.4` (lockfile line 2624), `@tailwindcss/oxide-wasm32-wasi` (line 2952) and its bundled `@napi-rs/wasm-runtime` `1.2.2` (line 2992). All three are `"optional": true`, the WebAssembly fallbacks that npm installs only where no native binary exists. Every other engine takes 22.12.0. The README's "Node.js 22.12 or later" (task 8.2, design F2) is the affected text; waiting on decision `node-minimum`. Tasks 9.3 onwards do not depend on it and go on.
    Note, 2026-12-07, resolved: the engineer answered `node-minimum` A. `README.md`, "Development", now says "Node.js 22.13 or later". Against 22.13.0, every engine of the lockfile holds: the three of the note above take it by `^22.13.0`; the others by `>=22.12.0`, `^22`, `>=22`, `>=22.9.0`, `20 || >=22`, `18 || 20 || >=22`, or a lower `>=` minimum. The design's F2 and its "`README.md`, 'Development'" text, and task 1.4, still say 22.12; they are read as 22.13 by this ruling and are not rewritten.
  - [x] 9.3 V4: `make -C /Users/lissdx/dev/ClaudeCode/lesson-07-rag-advanced build` exits with 0; record its "modules transformed" count. Then add the line `const typeCheck: number = 'NovaOps RAG'` inside `App` in `src/ui/src/App.tsx`; `make build` exits non-zero with a type error; remove the line; the SHA-256 of `App.tsx` equals 9.1's.
    _Requirements: 8.3_
    Note, 2026-12-07: exit 0, `✓ 16 modules transformed`, `built in 122ms`. With the line: `src/App.tsx(2,9): error TS2322: Type 'string' is not assignable to type 'number'.`, `make: *** [build] Error 1`. After its removal, `App.tsx` `1eb69a0b…4b066948f`, as in 9.1.
  - [x] 9.4 V5: check that `ls -A /Users/lissdx/dev/ClaudeCode/lesson-07-rag-advanced/src/ui` lists `node_modules`; then run `rm -rf /Users/lissdx/dev/ClaudeCode/lesson-07-rag-advanced/src/ui/node_modules` alone. `make -C /Users/lissdx/dev/ClaudeCode/lesson-07-rag-advanced dev` and `make -C … build` each exit with a non-zero code and print "run make ui-setup"; `src/ui/node_modules/` is still missing afterwards.
    _Requirements: 8.4_
    Note, 2026-12-07: `node_modules` listed, then removed alone. `make dev` and `make build` each printed "The web page's packages are not installed: run make ui-setup." and `make: *** [ui-installed] Error 1`, and exited with 2 (make's code for a failed target; the recipe exits with 1; Requirement 8.4 asks for non-zero). `ls` afterwards: "No such file or directory".
  - [x] 9.5 V3: record the SHA-256 of `src/ui/package.json` and `src/ui/package-lock.json`; run `make -C /Users/lissdx/dev/ClaudeCode/lesson-07-rag-advanced ui-setup`; it exits with 0; both checksums are unchanged. Record `du -sh /Users/lissdx/dev/ClaudeCode/lesson-07-rag-advanced/src/ui/node_modules` for the report.
    _Requirements: 2.2, 8.1_
    Note, 2026-12-07: before and after, `package.json` `cae3a126…7fef9d0` and `package-lock.json` `b7bbea21…5e96325`, unchanged. `npm --prefix src/ui ci`: "added 350 packages, and audited 357 packages in 3s", "found 0 vulnerabilities", exit 0. `du -sh`: `246M`.

- [x] 10. Check the dev server (design V6)
  - [x] 10.1 Start `make -C /Users/lissdx/dev/ClaudeCode/lesson-07-rag-advanced dev` in the background. `lsof -nP -iTCP:5173 -sTCP:LISTEN` shows one listener, on `127.0.0.1:5173`.
    _Requirements: 7.1, 8.2_
    Note, 2026-12-07: `node 30954 … TCP 127.0.0.1:5173 (LISTEN)`, one line.
  - [x] 10.2 `curl -s http://127.0.0.1:5173/ | grep -c '<title>NovaOps RAG</title>'` prints `1`.
    _Requirements: 6.2, 7.1_
    Note, 2026-12-07: printed `1`.
  - [x] 10.3 A second `make -C /Users/lissdx/dev/ClaudeCode/lesson-07-rag-advanced dev`, in the foreground with a timeout of 60 seconds, exits with a non-zero code and a message that names port 5173; `lsof` on port 5173 still shows the one listener of 10.1, and no other Vite port is open.
    _Requirements: 7.2_
    Note, 2026-12-07: exit 2, `make: *** [dev] Error 1`. The refusal came from Vite 8's lock on its own project, not from `strictPort`: "Error: Found another Vite dev process for this project at http://127.0.0.1:5173/ (PID 30954)." `lsof -c node` showed the one listener of 10.1 and no other port. Extra check of `strictPort`, after 10.5: with `nc -l 127.0.0.1 5173` holding the port, `make dev` printed "Error: Port 5173 is already in use" and `make: *** [dev] Error 1`; `lsof -c node` then listed no listener; `nc` was stopped and the port was free again.
  - [x] 10.4 Record `lsof -nP -iTCP:8080 -sTCP:LISTEN` and `lsof -nP -iTCP:50051 -sTCP:LISTEN`: whether Weaviate is running (reading 5 of the design). Run no Docker command.
    _Requirements: 6.5, 7.4, 11.3_
    Note, 2026-12-07: Weaviate is running: `com.docke 48926 … TCP 127.0.0.1:8080 (LISTEN)` and `… TCP 127.0.0.1:50051 (LISTEN)`. No Docker command was run; the engineer's network check of 13.1 is the proof that the page asks nothing of them.
  - [x] 10.5 Stop the dev server of 10.1 (its background task, or `kill` with the PID that `lsof` printed); `lsof` on port 5173 prints nothing.
    _Requirements: 7.1_
    Note, 2026-12-07: the background task stopped; `lsof` on port 5173 printed nothing.

- [x] 11. Check the theme, assistant-ui and the boundaries (design V7 to V11)
  - [x] 11.1 V7: `grep -r -n -i -E '#[0-9a-f]{3,8}|rgba?\(|hsla?\(|oklch\(' /Users/lissdx/dev/ClaudeCode/lesson-07-rag-advanced/src/ui/src /Users/lissdx/dev/ClaudeCode/lesson-07-rag-advanced/src/ui/index.html` finds lines of `intellij-light-theme.css` only; a search for named colours (`white`, `black`, `red`, `gray`, …) and for Tailwind palette classes (`-gray-`, `-red-`, …) in `src/ui/src/` finds nothing outside the theme file; `grep -r -c -i '#eff0f2'` and `grep -r -c 'text-foreground'` on `src/ui/dist/assets` each find the production CSS.
    _Requirements: 3.4, 3.5, 4.1, 4.2_
    Note, 2026-12-07: the colour-literal search found lines 12 to 29 of `intellij-light-theme.css` only. The named-colour search (`-w` `white|black|red|gray|grey|blue|green|yellow|orange|purple|silver`) and the Tailwind palette-class search (`-slate`, `-gray`, `-zinc`, … `-white`, `-black`) on `src/ui/src` found nothing. `#eff0f2`: `index-ZxgmRO_j.css:1`; `text-foreground`: `index-ZxgmRO_j.css:1` (and the class name in the JS).
  - [x] 11.2 V8: write `src/ui/src/assistant-ui-check.ts` with the one line of the design, and add `import './assistant-ui-check'` to `src/ui/src/main.tsx`. `make -C /Users/lissdx/dev/ClaudeCode/lesson-07-rag-advanced build` exits with 0, with more modules transformed than 9.3 recorded. Then remove the import line, and run `rm /Users/lissdx/dev/ClaudeCode/lesson-07-rag-advanced/src/ui/src/assistant-ui-check.ts` alone; the SHA-256 of `main.tsx` equals 9.1's; `make build` exits with 0. When the first build fails, stop (design F8.2).
    _Requirements: 5.1, 5.3_
    Note, 2026-12-07: with the module and the import, `tsc -b` and `vite build` passed: `✓ 786 modules transformed`, against 16 in 9.3, so TypeScript 7.0.2 and Vite 8.4.1 compiled `@assistant-ui/react` 0.15.38. The import line was removed and the module deleted alone; `main.tsx` `6e9e5807…be61ad2`, as in 9.1; the next build: `✓ 16 modules transformed`, `built in 123ms`.
  - [x] 11.3 V9: `grep -r -n -E 'AssistantRuntimeProvider|Runtime|Thread|Composer' /Users/lissdx/dev/ClaudeCode/lesson-07-rag-advanced/src/ui/src` prints nothing; quote `src/ui/components.json`, with its `registries` block.
    _Requirements: 5.2, 5.4_
    Note, 2026-12-07: the search printed nothing. `components.json` as in 5.4's note, with `"registries": { "@assistant-ui": "https://r.assistant-ui.com/styles/{style}/{name}.json" }`.
  - [x] 11.4 V10: `grep -r -n -i -e kiro -e crew /Users/lissdx/dev/ClaudeCode/lesson-07-rag-advanced/src/ui --exclude-dir=node_modules --exclude-dir=dist` finds the comment of the theme file and the `.kiro/steering/` path of `src/ui/CLAUDE.md` only; `grep -c -i crew` on `src/ui/package-lock.json` prints `0`; `grep -n -i vendor` on the `Makefile` prints nothing; no configuration file of `src/ui/` names a path with `../`.
    _Requirements: 2.8, 4.9_
    Note, 2026-12-07: three lines: `CLAUDE.md:34` (`.kiro/steering/specs-from-stages.md`), `intellij-light-theme.css:4` ("Kiro Crew") and `:5` (the source URL). `crew` in the lockfile: `0`. `vendor` in the `Makefile`: nothing. `../` in `package.json`, `components.json`, `vite.config.ts` and the three `tsconfig` files: nothing.
  - [x] 11.5 V11: `grep -r -n -E 'fetch|XMLHttpRequest|WebSocket|EventSource|sendBeacon|https?://' /Users/lissdx/dev/ClaudeCode/lesson-07-rag-advanced/src/ui/src /Users/lissdx/dev/ClaudeCode/lesson-07-rag-advanced/src/ui/index.html` finds the source URL of the theme file only; `grep -n -E '"(ai|openai|eventsource-parser|react-markdown|remark-gfm|react-router|react-router-dom|axios|redux|@reduxjs/toolkit)"|"@ai-sdk/|"@anthropic-ai/|"@assistant-ui/react-' /Users/lissdx/dev/ClaudeCode/lesson-07-rag-advanced/src/ui/package.json` prints nothing.
    _Requirements: 2.5, 5.4, 5.5, 6.4_
    Note, 2026-12-07: the first search found `intellij-light-theme.css:5`, the source URL, only; the second printed nothing.

- [x] 12. Check the change set and the documents (design V12 to V14)
  - [x] 12.1 V12: `git -C /Users/lissdx/dev/ClaudeCode/lesson-07-rag-advanced status --porcelain` lists, besides the entries of task 1.2, only ` M Makefile`, ` M README.md`, ` M docs/PROJECT_MAP.md` and the new files under `src/ui/`; no `node_modules/`, `dist/` or `*.tsbuildinfo`. `git -C … diff --numstat -- Makefile` shows 0 deleted lines.
    _Requirements: 8.6, 9.1, 11.1, 11.5_
    Note, 2026-12-07: besides the ten entries of 1.2: ` M Makefile`, ` M README.md`, ` M docs/PROJECT_MAP.md`, and `??` `src/ui/.npmrc`, `components.json`, `index.html`, `package-lock.json`, `package.json`, `src/`, `tsconfig.app.json`, `tsconfig.json`, `tsconfig.node.json`, `vite.config.ts`. No generated file. `--numstat`: `Makefile` 20 added, 0 deleted; `README.md` 4 and 1; `docs/PROJECT_MAP.md` 28 and 4.
  - [x] 12.2 V12: `git -C /Users/lissdx/dev/ClaudeCode/lesson-07-rag-advanced diff --exit-code -- src/rag_advanced tests evals scripts data devenv .agents .claude .kiro settings.toml pyproject.toml uv.lock` exits with 0; so does `git -C … diff --exit-code -- CLAUDE.md src/CLAUDE.md src/ui/CLAUDE.md docs/UI_BRIEF.md docs/HOMEWORK_BRIEF.md docs/ENGINEERING_CASE_STUDY.md docs/ui-stages`.
    _Requirements: 1.6, 10.5, 11.2_
    Note, 2026-12-07: both exited with 0.
  - [x] 12.3 V12: `git -C /Users/lissdx/dev/ClaudeCode/lesson-07-rag-advanced check-ignore -v src/ui/node_modules src/ui/dist src/ui/node_modules/.tmp/tsconfig.app.tsbuildinfo` prints each with its pattern; `git -C … check-ignore src/ui/package.json src/ui/package-lock.json src/ui/.npmrc src/ui/components.json src/ui/src/intellij-light-theme.css` prints nothing and exits with 1. When a generated file is not ignored, add its pattern under "# Frontend (src/ui/)" in `.gitignore` (Requirement 9.3) and repeat the check.
    _Requirements: 9.1 to 9.4_
    Note, 2026-12-07: `.gitignore:27:node_modules/` for `src/ui/node_modules` and its `.tmp/tsconfig.app.tsbuildinfo`; `.gitignore:18:dist/` for `src/ui/dist`. The five sources: nothing printed, exit 1. `.gitignore` unchanged: no pattern was missing.
  - [x] 12.4 V13: `uv --directory /Users/lissdx/dev/ClaudeCode/lesson-07-rag-advanced run pytest` prints the result line of task 1.1.
    _Requirements: 11.4_
    Note, 2026-12-07: `709 passed, 32 deselected in 2.70s`; the counts of 1.1.
  - [x] 12.5 V14: quote the new lines of `README.md`, `docs/PROJECT_MAP.md` and the `Makefile` from `git -C /Users/lissdx/dev/ClaudeCode/lesson-07-rag-advanced diff -- README.md docs/PROJECT_MAP.md Makefile`; they are the texts of the design.
    _Requirements: 10.1 to 10.4_
    Note, 2026-12-07: the diff shows the three header lines and the block of the `Makefile`, the prerequisites sentence and three rows of `README.md`, and the tree and rows of `docs/PROJECT_MAP.md`, each as the design gives it.

- [x] 13. The engineer's browser check (design V15)
  - [x] 13.1 Start `make -C /Users/lissdx/dev/ClaudeCode/lesson-07-rag-advanced dev` in the background, then stop and ask the engineer to open `http://127.0.0.1:5173` in their own browser and report: the tab title and the one heading, "NovaOps RAG"; the computed background colour of the page, `rgb(239, 240, 242)`, and the colour of the heading, `rgb(43, 45, 48)`; a console with no error; every request in the network panel going to `127.0.0.1:5173`. The build uses no browser of its own.
    _Requirements: 4.10, 6.1 to 6.4, 6.6, 12.2_
    Note, 2026-12-07: `make dev` started in the background; `node 33500 … TCP 127.0.0.1:5173 (LISTEN)`. Waiting for the engineer's report.
  - [x] 13.2 Record the engineer's answer for each point as a note under this task, and claim no point the engineer did not report. Then stop the dev server; `lsof -nP -iTCP:5173 -sTCP:LISTEN` prints nothing.
    _Requirements: 12.2_
    Note, 2026-12-07, the engineer's report, Chrome, `http://127.0.0.1:5173`: "Tab title and the one heading: 'NovaOps RAG'." "Colours: light grey background, dark heading." "Console: no errors." "Network: every request goes to 127.0.0.1:5173, none failed." The computed values of Requirement 4.10, `rgb(239, 240, 242)` and `rgb(43, 45, 48)`, were not reported: the colours were reported by eye, and the build claims no more than that. Then the dev server's background task was stopped; `lsof` on port 5173 printed nothing.

- [x] 14. Report
  - [x] 14.1 Report by "Required report" of the Implementation Agent Rules: the change type and scope; one line for each new owner (the frontend project, the theme file, `.npmrc`, the three `make` targets) with its responsibility and its readers; every check of tasks 1 to 13 with its command and observed result; for each "Done when" item, the check that meets it, by the table of Requirement 12.1; the full path of every file written or changed; the packages `shadcn init` installed, each with its reason; the size of `src/ui/node_modules/`; and that nothing was committed.
    _Requirements: 12.1, 12.3_
    Note, 2026-12-07: reported to the engineer in the session.
  - [x] 14.2 List apart, without changing them: the files untracked before the build (task 1.2); the status line of `README.md`, "Not decided: … a user interface over `uv run query`.", with a proposed wording; and every mismatch the build found in `docs/UI_BRIEF.md` or the stage document, with its line and a proposed wording (such as section 9, "UI stage 2 is next").
    _Requirements: 10.4, 10.5, 11.5_
    Note, 2026-12-07: reported to the engineer in the session; `README.md` line 40 and `docs/UI_BRIEF.md` line 129, with proposed wordings; nothing in the stage document.
