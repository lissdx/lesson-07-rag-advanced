# Project map

Where everything in this project lives and what each place is for. This map is the only description of the project structure; other documents link here. Update it in the same change that adds, moves or removes a place. A place is listed only when it exists or is decided.

```text
lesson-07-rag-advanced/
├── README.md
├── CLAUDE.md
├── pyproject.toml
├── uv.lock
├── .python-version
├── .gitignore
├── .env.example
├── .agents/
│   └── skills/
│       └── settings-from-toml/
├── .claude/
│   └── skills/
│       └── settings-from-toml  -> ../../.agents/skills/settings-from-toml
├── devenv/
│   └── docker/
│       └── compose.yaml
├── data/
│   ├── handbook/
│   └── manager_playbook/
├── evals/
│   └── eval_questions.jsonl
├── docs/
│   └── PROJECT_MAP.md
├── src/
│   ├── CLAUDE.md
│   └── rag_advanced/
│       └── __init__.py
└── tests/
    └── CLAUDE.md
```

| Path | Holds | Purpose |
| --- | --- | --- |
| `README.md` | What the project is, the four exercises, where the data comes from and the development commands | Entry point for a person or an agent |
| `CLAUDE.md` | How an agent works here: names, uv, no model calls, secrets, git | Loaded by Claude Code in a session started here |
| `pyproject.toml` | The Python package, its dependencies and the pytest settings | Install and run everything with `uv` |
| `uv.lock` | The exact versions of the dependencies | Written by `uv`; keeps every install the same |
| `.python-version` | The Python version of the project | Read by `uv` to pick the interpreter |
| `.gitignore` | What git does not track: the IDE, secrets, the environment, caches and local vector stores | Keeps `.env` and `.venv` out of git |
| `.env.example` | The names of the secrets, without values | Copied to `.env`, which holds the real key |
| `.agents/skills/settings-from-toml/` | The skill that builds the settings module and its tests from `settings.toml` | Run after every change to `settings.toml`; read by Codex |
| `.claude/skills/settings-from-toml` | A link to the same skill | Lets Claude Code find it |
| `devenv/docker/compose.yaml` | The local stack for development: one Weaviate node, ports bound to `127.0.0.1` | Start it before ingest and query |
| `data/handbook/`, `data/manager_playbook/` | The NovaOps corpus, copied from the course lab, with frontmatter per document | What the pipeline ingests and retrieves from |
| `evals/eval_questions.jsonl` | The labelled test set: the course lab's questions, our Lesson 06 questions and new ones, each with its expected source files and category | What the eval of exercise 2 runs |
| `docs/PROJECT_MAP.md` | This map | Where everything lives |
| `src/CLAUDE.md` | The code rules and the Implementation Agent Rules | Loaded when an agent works on code; imported by `tests/CLAUDE.md` |
| `src/rag_advanced/` | The pipeline package | The code of the four exercises |
| `tests/` | The tests; no `__init__.py` | Run them with `uv run pytest` |
