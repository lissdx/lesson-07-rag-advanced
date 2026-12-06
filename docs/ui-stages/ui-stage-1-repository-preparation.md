# UI Stage 1 — Repository Preparation

## Context

Project: `lesson-07-rag-advanced`.

The NovaOps RAG pipeline and its evaluation framework are already implemented. The original homework stages 1–11 are completed.

The next objective is to build a standalone web application over the existing RAG pipeline, as described in `docs/UI_BRIEF.md`.

The UI development follows an independent sequence of UI stages. Each stage has its own specification, implementation plan and acceptance criteria.

## Objective

Prepare the existing repository for the development of the standalone NovaOps RAG web application.

Establish the directory structure, development rules, specification workflow and documentation boundaries before introducing frontend or HTTP server implementation.

Preserve the existing RAG pipeline, CLI commands, evaluation framework and their engineering conventions.

## Research

Review the existing repository:

- `CLAUDE.md`
- `src/CLAUDE.md`
- `tests/CLAUDE.md`
- `.kiro/steering/`
- `.kiro/specs/`
- `.gitignore`
- `docs/PROJECT_MAP.md`
- `docs/HOMEWORK_BRIEF.md`
- `docs/UI_BRIEF.md`

Review the specification workflow established in `crew-sdk-chat-lab` as a reference for organizing stages and specifications.

Reuse applicable engineering practices without introducing dependencies on that project.

Identify existing rules that are Python-specific and should not be imposed on TypeScript or React development.

Report any conflicting instructions before changing their scope.

## Target Repository Structure

The following structure shows only the areas relevant to UI development. All existing project files and directories are preserved.

```
lesson-07-rag-advanced/
├── .kiro/
│   ├── steering/
│   │   └── specs-from-stages.md
│   └── specs/
│       └── ui-stage-1-repository-preparation/
├── docs/
│   ├── HOMEWORK_BRIEF.md
│   ├── PROJECT_MAP.md
│   ├── UI_BRIEF.md
│   └── ui-stages/
│       └── ui-stage-1-repository-preparation.md
└── src/
    ├── CLAUDE.md
    ├── rag_advanced/
    │   └── ...
    └── ui/
        └── CLAUDE.md
```

Do not create directories or placeholder implementation modules for future stages unless required by the current stage.

## Requirements

### 1. Frontend Workspace

Create `src/ui/` as the dedicated workspace for the standalone web application.

The frontend will be an independent npm project within the existing repository.

At this stage, the directory contains its development instructions only.

Do not initialize Vite, npm or React yet.

### 2. Frontend Engineering Rules

Create `src/ui/CLAUDE.md`.

Establish engineering rules appropriate for frontend development:

- Use TypeScript and React conventions.
- Reuse established components before implementing custom components.
- Preserve clear boundaries between UI components, application state and backend communication.
- Keep each concept under a single authoritative owner.
- Avoid speculative abstractions and unnecessary dependencies.
- Preserve the established Implementation Agent Rules where they apply independently of the programming language.
- Follow official documentation and supported integration points.
- Pin dependency versions and preserve dependency lockfiles when dependencies are introduced.
- Follow the requirements and accepted decisions of the current UI stage.
- Do not introduce functionality belonging to subsequent stages.

Preserve all existing repository-wide safety, secrets, model-call and Git rules.

Do not introduce detailed frontend architecture conventions before they are needed.

### 3. Python Engineering Rules

Update `src/CLAUDE.md` to clarify that its Python-specific coding conventions apply to Python code.

The frontend-specific conventions belong to `src/ui/CLAUDE.md`.

Preserve the existing Python rules and Implementation Agent Rules.

Do not modify the behavior or structure of existing Python applications.

### 4. Specification Workflow

Establish `.kiro/steering/specs-from-stages.md`, adapting the existing specification workflow from `crew-sdk-chat-lab`.

The workflow must establish the following rules:

- One UI stage produces one specification.
- UI stage documents reside in `docs/ui-stages/`.
- UI stage documents follow the naming convention `ui-stage-<N>-<name>.md`.
- UI specifications reside in `.kiro/specs/ui-stage-<N>-<name>/`.
- `docs/UI_BRIEF.md` provides product and architectural context, not additional stage requirements.
- The current UI stage document is the authoritative source of its requirements.
- The specification must remain within the scope of its stage.
- Acceptance criteria come from the stage document.
- Unresolved decisions must be presented to the engineer rather than silently decided by Spec Builder.
- Stages are implemented in sequence.
- A subsequent stage starts only after the preceding stage has been accepted.

Preserve the existing homework specifications and their numbering.

### 5. Repository Hygiene

Update the existing root `.gitignore` for frontend development artifacts.

Exclude generated dependencies, build output and local development caches.

Reuse applicable existing ignore rules rather than duplicating them.

Do not exclude frontend source code, configuration files or `package-lock.json`.

Preserve all existing Python and secrets-related ignore rules.

### 6. Project Documentation

Update `docs/PROJECT_MAP.md` to describe:

- The frontend workspace.
- Frontend development instructions.
- The UI Brief.
- The UI stage documents.
- The specification workflow and UI specification naming convention.

Preserve `docs/PROJECT_MAP.md` as the authoritative description of the repository structure.

Add a reference from `docs/HOMEWORK_BRIEF.md` to `docs/UI_BRIEF.md`.

Keep the original homework scope and its completed stages unchanged.

## Engineering Constraints

- The web application is standalone.
- No dependency on Kiro Crew or Crew SDK Chat Lab is introduced.
- Existing RAG functionality remains unchanged.
- No new application code is introduced.
- No dependencies are installed.
- No model calls are made.
- No database operations are performed.
- No commits or pushes without the engineer's explicit authorization.

## Out of Scope

- npm project initialization.
- React, TypeScript and Vite configuration.
- Tailwind CSS configuration.
- IntelliJ Light theme implementation.
- assistant-ui installation and integration.
- Chat UI implementation.
- Stage Log implementation.
- FastAPI server implementation.
- HTTP and SSE contracts.
- RAG pipeline modifications.
- Database configuration or migrations.
- Changes to evaluation logic.
- Refactoring existing Python code.
- Production deployment infrastructure.

## Acceptance Criteria — Done When

1. The `src/ui/` workspace exists with its own `CLAUDE.md`.
2. Python-specific and frontend-specific engineering conventions have clearly defined scopes.
3. The existing Implementation Agent Rules and repository-wide safety rules are preserved.
4. The specification workflow for UI stages is documented in `.kiro/steering/`.
5. UI stage documents and specifications have clearly defined locations and naming conventions.
6. The existing homework specifications remain unchanged.
7. `.gitignore` covers generated frontend artifacts without excluding source files or lockfiles.
8. `docs/PROJECT_MAP.md` reflects the new repository structure.
9. `docs/HOMEWORK_BRIEF.md` references `docs/UI_BRIEF.md`.
10. No application code, frontend dependencies or backend dependencies are introduced.
11. No existing RAG implementation, CLI behavior, evaluation logic or configuration is changed.
12. The final change set contains only the authorized repository preparation and documentation changes.

## Expected Deliverables

Produce a specification containing:

- Research findings.
- Requirements.
- Technical design.
- Implementation tasks.
- Verification plan.

The implementation must result in a repository prepared for UI Stage 2 — Dependencies and Empty Page.

Do not begin implementation until the specification and implementation plan have been reviewed and approved.
