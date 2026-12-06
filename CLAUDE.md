# Agent instructions

Lesson 07 homework: a production RAG pipeline over the NovaOps handbook and manager
playbook. The project and its layout:

@README.md
@docs/PROJECT_MAP.md

Then read the specs that your task names. The specs are the rules; this file only adds
how to work here.

- **Code rules.** The rules for writing and changing code are in `src/CLAUDE.md`: its
  project rules for the Python code, its Implementation Agent Rules for all code. The
  rules of the frontend are in `src/ui/CLAUDE.md`. Claude Code loads `src/CLAUDE.md`
  when an agent works on a file under `src/`, and `src/ui/CLAUDE.md` as well under
  `src/ui/`; `tests/CLAUDE.md` imports `src/CLAUDE.md` for `tests/`.
- **Names.** They hold for every language, except where an item says the Python code.
  - **Role.** A name states the role of what it holds, in full, with its pattern
    (`RerankingStrategyFactory`). A public implementation ends in the name of what it
    implements (`ListwiseRerankingStrategy`, `RetrievalProcessorHandler`,
    `QuestionMessage`).
  - **Library names.** Our names are ours: when a library class has the same name, the
    import renames the library's class (`from openai import OpenAI as OpenAIClient`),
    never ours.
  - **Suffixes (Python code).** A string that names a thing ends in `_name` (`strategy_name`); a
    settings key and a command-line parameter keep their own word (`strategy`,
    `--strategy`). A variable or parameter that holds a table of the settings ends in
    `_settings` (`llm_settings`); the settings model classes keep the names the settings
    module gives them.
  - **Verbs.** One action, one verb, in code and in test names: `create` makes a new
    object on each call, `returns` gives back a value, `yields` gives items one at a
    time, `passes` hands a value to another object; `give`, `make` and `build` are not
    used.
  - **Tests.** In the Python code, a test is named `test_<unit>_<what it does>[_<condition or outcome>]`. A
    test double is `Stub<Kind>` (`StubOpenAIClient`), or `<Behaviour><Kind>` when it
    behaves in a special way (`FailingReranker`); the word `fake` is not used, and what a
    double records is named for what it holds (`requests`) or `log`.
  - **Modules and folders.** In the Python code, each public implementation of an
    interface, such as a handler or a strategy, has a module of its own, named after it
    in snake_case; a private helper (`_Name`) lives in the module of the class it serves;
    `tests/` has no `__init__.py`, so every test file name is unique in the project. A
    folder is a short noun for its area.
- **Pipelines (Python code).** Pipelines are built on yapypl (`from yapypl import ...`), taken from its
  git tag in `pyproject.toml`; only its public names are used.
- **Python through uv.** `uv sync` installs the environment; `uv run pytest` runs the
  ordinary tests.
- **No model calls.** Never call OpenAI or any other model. Integration tests
  (`uv run pytest -m integration`) run only on Yuri's explicit word.
- **Secrets.** Never read, print or copy `.env`; the names of the secrets are in
  `.env.example`.
- **Settings (Python code).** A change to `settings.toml` is followed by the `settings-from-toml`
  skill, which updates the settings module and its tests.
- **Lab code is read-only.** The course lab
  (`practice/lessons/lesson-07-rag-advanced/original/code/` in the course repository)
  may be read for reference, never changed.
- **Git.** Commit only when Yuri asks.
