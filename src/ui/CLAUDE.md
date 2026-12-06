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
