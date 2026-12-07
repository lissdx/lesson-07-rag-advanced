# UI Stage 2 — Frontend Foundation

## Context

Project: `lesson-07-rag-advanced`.

UI Stage 1 — Repository Preparation is implemented. The repository contains the dedicated frontend workspace `src/ui/`, frontend engineering rules and the specification workflow for UI stages.

The existing NovaOps RAG pipeline, CLI commands and evaluation framework remain independent of the frontend.

Our objective is to build a standalone web application using assistant-ui and our own FastAPI backend in subsequent stages.

## Objective

Establish a working, reproducible frontend foundation for the standalone NovaOps RAG web application.

By the end of Stage 2, the application must start in a web browser and display an empty page with the title "NovaOps RAG", using the IntelliJ Light color palette.

The frontend development environment, dependency management, styling infrastructure, assistant-ui foundation and production build must be operational.

No chat functionality or backend integration is introduced.

## Research

Investigate the current official documentation and supported installation procedures for:

- React 19.
- TypeScript.
- Vite.
- Tailwind CSS 4.
- shadcn/ui.
- assistant-ui.

Determine:

- Compatible Node.js and npm versions.
- Compatible versions of the frontend dependencies and their peer dependencies.
- The supported installation approach for assistant-ui in a standalone React and Vite application.
- The minimum infrastructure required by assistant-ui's official components.
- The supported theme configuration mechanism.
- Development server configuration and production build verification.

Use official documentation and official examples as the primary sources.

Do not assume that the dependency versions or frontend configuration of `crew-sdk-chat-lab` are appropriate for this application.

Report compatibility problems and unresolved architectural decisions to the engineer.

## Target Architecture

```
Web Browser
     |
Vite Development Server
     |
Standalone React Application
     |
     +-- assistant-ui foundation
     +-- shadcn/ui infrastructure
     +-- Tailwind CSS
     +-- IntelliJ Light theme
```

The existing Python application is not involved in frontend startup or execution.

The frontend must not depend on Kiro Crew, Crew App SDK, Crew Gateway or Crew SDK Chat Lab.

## Requirements

### 1. Frontend Project

Initialize an independent npm project within the existing `src/ui/` workspace.

Use:

- React 19.
- TypeScript.
- Vite.
- npm.

Follow the frontend engineering rules established in UI Stage 1.

Preserve `src/ui/CLAUDE.md`.

Reuse the official Vite React and TypeScript project structure wherever appropriate.

Remove unnecessary demonstration content from the scaffold.

Do not introduce speculative application modules, services or architectural layers.

### 2. Dependency Management

Determine a compatible set of dependency versions during specification design.

Use exact versions in `package.json`, in accordance with `src/ui/CLAUDE.md`.

Maintain `package-lock.json` as the authoritative dependency resolution.

The frontend must be reproducibly installable using `npm ci`.

Document the required Node.js and npm versions.

Do not bypass dependency compatibility checks using `--force` or `--legacy-peer-deps`.

Do not install dependencies belonging exclusively to subsequent stages.

### 3. Styling Infrastructure

Configure Tailwind CSS 4 using its supported Vite integration.

Establish the styling infrastructure required by assistant-ui's official components, including the applicable shadcn/ui configuration.

Use official component installation mechanisms and supported integration points.

Do not recreate standard UI components unnecessarily.

The specific shadcn/ui style and component infrastructure must be compatible with the selected assistant-ui version.

### 4. IntelliJ Light Theme

The application uses the IntelliJ Light color palette as its visual foundation.

The reference is the `intellij-light` theme defined in:

`https://github.com/kirodotdev/KiroCrew/blob/d8aee993243489b4cbfb5fa4b91151dfbf39d7d3/website/src/styles/theme-palettes.css#L627-L651`

Reuse only the relevant color values from this palette.

Map those values to the CSS variables required by our own application and assistant-ui's styling infrastructure.

Maintain the IntelliJ Light theme in one project-owned CSS file.

Preserve the standard CSS entry point required by the selected frontend toolchain.

Document the source of the palette and preserve applicable licensing and attribution.

Do not import or vendor:

- Crew UI components.
- Crew App SDK.
- Crew stylesheets.
- Crew fonts or other assets.
- Crew Tailwind configuration.
- Other Crew themes.

Do not introduce a Crew vendoring script or a `make vendor` target.

No Kiro Crew checkout or installation is required to build or run the application.

### 5. assistant-ui Foundation

Install and configure the assistant-ui foundation required for the subsequent Chat UI stage.

Use the official standalone React integration.

Prepare the supported component configuration and required frontend infrastructure.

Verify that the installed assistant-ui package can be imported and compiled using the selected React, TypeScript and Vite configuration.

Do not implement a chat runtime, message transport, message history, composer, mock conversation or model integration.

The choice and integration of the chat runtime belong to UI Stage 3.

Do not introduce Vercel AI SDK, an LLM provider SDK, a cloud service or a backend framework unless separately required and approved.

### 6. Empty Application Page

Implement a minimal standalone application page.

The page displays the title:

**NovaOps RAG**

The page uses the IntelliJ Light color palette.

The document title is also "NovaOps RAG".

Do not display sample conversations, chat controls, stage logs or unrelated scaffold content.

The application must render without backend communication.

### 7. Development Environment

The Vite development server listens on:

`127.0.0.1:5173`

If the port is unavailable, startup must fail clearly rather than silently selecting a different port.

The frontend must start independently of the Python application and local vector database.

No API proxy, CORS configuration or HTTP server is required at this stage.

Backend connectivity and the `/api` development proxy belong to UI Stage 5.

### 8. Makefile Commands

Extend the existing root `Makefile` with:

| Command | Responsibility |
| --- | --- |
| `make ui-setup` | Install frontend dependencies from the committed lockfile |
| `make dev` | Start the standalone frontend development server |
| `make build` | Type-check and build the standalone production frontend |

The commands operate on the npm project in `src/ui/`.

Preserve the existing Makefile targets and their behavior.

Do not modify the existing Python setup process.

Do not automatically install dependencies as part of `make dev` or `make build`.

### 9. Verification and Documentation

Verify:

- Installation from the lockfile.
- TypeScript compilation.
- Vite production build.
- Development server startup.
- Browser rendering of the empty application page.
- Application of the IntelliJ Light palette.
- Compatibility of the installed assistant-ui foundation.
- Absence of backend and model communication.

Update `docs/PROJECT_MAP.md` to reflect the actual frontend structure and new developer commands.

Document the frontend prerequisites, setup and startup commands.

Preserve the existing Python application and its engineering conventions.

Run the existing ordinary Python regression test suite without enabling integration or Weaviate tests.

## Engineering Constraints

- The application is fully standalone.
- Reuse before rewrite.
- Follow official framework conventions and supported integration points.
- Introduce only dependencies justified by the current stage.
- Do not modify the existing RAG pipeline, CLI commands or evaluation framework.
- Do not introduce Python dependencies.
- Do not perform database operations.
- Do not make model calls.
- Do not access or modify `.env`.
- Do not commit or push without the engineer's explicit authorization.

## Out of Scope

- Chat UI implementation.
- Chat Runtime selection and integration.
- Message composer.
- Message history.
- Sample conversation.
- Access level selection.
- Markdown answer rendering.
- Stage Log.
- FastAPI server.
- API contracts.
- HTTP client implementation.
- SSE and WebSockets.
- RAG pipeline integration.
- Authentication and authorization.
- Additional state management libraries.
- Crew component or asset vendoring.
- Production deployment infrastructure.

## Acceptance Criteria — Done When

1. The independent npm project exists under `src/ui/`.
2. Compatible frontend dependency versions are documented and pinned.
3. `make ui-setup` successfully installs dependencies from `package-lock.json`.
4. `make dev` starts the application on `127.0.0.1:5173`.
5. The browser displays the empty application page titled "NovaOps RAG".
6. The IntelliJ Light palette is correctly applied through the local theme CSS file.
7. Tailwind CSS and the required component infrastructure are operational.
8. The installed assistant-ui foundation passes import and compilation verification.
9. TypeScript verification and `make build` succeed.
10. No Crew installation, checkout, SDK, vendored stylesheet or runtime is required.
11. No backend server, database or LLM provider is required to start or render the application.
12. Existing Python regression tests pass without introducing new Python dependencies.
13. The existing RAG pipeline, CLI, evaluation framework and previous Makefile targets remain unchanged.
14. The frontend structure, prerequisites and developer commands are documented.
15. No functionality belonging to subsequent stages is introduced.

## Expected Deliverables

Produce a specification containing:

- Research findings.
- Requirements.
- Technical design.
- Implementation tasks.
- Verification plan.

The implementation must result in a working standalone frontend foundation, ready for UI Stage 3 — Chat on a Stand-in.

Do not begin implementation until the specification and implementation plan have been reviewed and approved by the engineer.
