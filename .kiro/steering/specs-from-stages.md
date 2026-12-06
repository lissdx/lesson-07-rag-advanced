# Specs from stages

How a spec of a UI stage is written. Read by Spec Builder and by any agent that writes a spec, a design or a task plan.

1. **One stage, one spec.** A spec is written from exactly one stage document, `docs/ui-stages/ui-stage-<N>-<name>.md`, and lives in a folder of its own, `.kiro/specs/ui-stage-<N>-<name>/`. The stages are numbered in the order of the roadmap in `docs/UI_BRIEF.md`.
2. **The brief is background, not a source of requirements.** `docs/UI_BRIEF.md` gives the vision, the target architecture, the stack, the engineering principles and the open questions. Read it to understand the stage; take requirements only from the stage.
3. **Stay inside the stage.** What the stage does not cover is out of scope. A decision the stage does not make is an open question for Yuri, not a choice the spec makes on its own.
4. **"Done when" is the acceptance.** The stage's "Done when" becomes the spec's acceptance criteria.
5. **Stages run in order.** A stage starts only when the previous stage works: its "Done when" is met.
