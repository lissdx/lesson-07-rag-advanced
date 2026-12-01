# Project map

Where everything in this project lives and what each place is for. This map is the only description of the project structure; other documents link here. Update it in the same change that adds, moves or removes a place. A place is listed only when it exists or is decided.

```text
lesson-07-rag-advanced/
├── README.md
├── CLAUDE.md
├── Makefile
├── pyproject.toml
├── settings.toml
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
├── .kiro/
│   └── specs/
├── devenv/
│   └── docker/
│       └── compose.yaml
├── scripts/
│   └── weaviate-ready.sh
├── data/
│   ├── handbook/
│   └── manager_playbook/
├── evals/
│   └── eval_questions.jsonl
├── docs/
│   ├── PROJECT_MAP.md
│   └── HOMEWORK_BRIEF.md
├── src/
│   ├── CLAUDE.md
│   └── rag_advanced/
│       ├── __init__.py
│       ├── settings.py
│       ├── db/
│       │   ├── collection_definition.py
│       │   └── chunk_database.py
│       ├── migrate/
│       │   └── main.py
│       ├── doctor/
│       │   └── main.py
│       ├── ingest/
│       │   ├── main.py
│       │   └── ingest_pipeline/
│       │       ├── feeder/
│       │       │   └── corpus_feeder_handler.py
│       │       ├── processors/
│       │       │   ├── tagging/
│       │       │   │   ├── subject_tagging_processor_handler.py
│       │       │   │   └── strategy/
│       │       │   ├── chunking/
│       │       │   │   ├── chunking_processor_handler.py
│       │       │   │   └── strategy/
│       │       │   └── embedding/
│       │       │       ├── embedding_processor_handler.py
│       │       │       └── strategy/
│       │       ├── splitters/
│       │       │   └── exploding/
│       │       │       └── chunk_exploding_splitter_handler.py
│       │       ├── collector/
│       │       │   └── chunk_replacement_collector_handler.py
│       │       └── shared/messages/
│       └── query/
│           ├── main.py
│           └── query_pipeline/
│               ├── feeder/
│               │   └── question_feeder_handler.py
│               ├── processors/
│               │   ├── rewriting/
│               │   │   ├── query_rewriting_processor_handler.py
│               │   │   └── strategy/
│               │   ├── planning/
│               │   │   ├── subject_planning_processor_handler.py
│               │   │   └── strategy/
│               │   ├── query_embedding/
│               │   │   ├── query_embedding_processor_handler.py
│               │   │   └── strategy/
│               │   ├── retrieval/
│               │   │   ├── retrieval_processor_handler.py
│               │   │   └── strategy/
│               │   ├── reranking/
│               │   │   ├── reranking_processor_handler.py
│               │   │   └── strategy/
│               │   ├── answering/
│               │   │   ├── answering_processor_handler.py
│               │   │   └── strategy/
│               │   └── citation/
│               │       └── citation_processor_handler.py
│               ├── collector/
│               │   └── cited_answer_collector_handler.py
│               └── shared/
│                   ├── query_request.py
│                   └── messages/
└── tests/
    ├── CLAUDE.md
    ├── db/
    ├── migrate/
    ├── doctor/
    ├── ingest/
    └── query/
```

Decided but not yet created: the eval code and results in `evals/`.

| Path | Holds | Purpose |
| --- | --- | --- |
| `README.md` | What the project is, the four exercises, where the data comes from and the development commands | Entry point for a person or an agent |
| `CLAUDE.md` | How an agent works here: names, uv, no model calls, secrets, git | Loaded by Claude Code in a session started here |
| `Makefile` | The developer's commands: `setup`, which brings the project into working order, its steps `bootstrap`, `weaviate-up`, `weaviate-ready`, `migrate` and `doctor`, and `weaviate-down` | Prepare the project and check that it is ready, before ingest |
| `pyproject.toml` | The Python package, its dependencies and the pytest settings | Install and run everything with `uv` |
| `settings.toml` | The non-secret settings of ingest, query and the eval, and the shared access groups, embedding model, subjects and Weaviate connection | The only list of settings and values; the settings module is built from it |
| `uv.lock` | The exact versions of the dependencies | Written by `uv`; keeps every install the same |
| `.python-version` | The Python version of the project | Read by `uv` to pick the interpreter |
| `.gitignore` | What git does not track: the IDE, secrets, the environment, caches and local vector stores | Keeps `.env` and `.venv` out of git |
| `.env.example` | The names of the secrets, without values | Copied to `.env`, which holds the real key |
| `.agents/skills/settings-from-toml/` | The skill that builds the settings module and its tests from `settings.toml` | Run after every change to `settings.toml`; read by Codex |
| `.claude/skills/settings-from-toml` | A link to the same skill | Lets Claude Code find it |
| `.kiro/specs/` | The specs of the stages, one folder per stage: `requirements.md`, `design.md`, `tasks.md` | The rules the code follows; read a stage's spec before building or changing it |
| `devenv/docker/compose.yaml` | The local stack for development: one Weaviate node, ports bound to `127.0.0.1` | Start it before ingest and query |
| `scripts/` | Operational scripts that `src/` does not import; `weaviate-ready.sh` waits until the local Weaviate answers ready | Run by the `Makefile` |
| `data/handbook/`, `data/manager_playbook/` | The NovaOps corpus, copied from the course lab, with frontmatter per document | What the pipeline ingests and retrieves from |
| `evals/` | The test set, the eval that runs the query pipeline over it with the three judges and Recall@k/MRR, and the eval results | Proves each change with numbers (exercises 2–4) |
| `evals/eval_questions.jsonl` | The labelled test set: the course lab's questions, our Lesson 06 questions and new ones, each with its expected source files and category | What the eval runs |
| `docs/PROJECT_MAP.md` | This map | Where everything lives |
| `docs/HOMEWORK_BRIEF.md` | What the homework asks, what is decided and where, why the code is cut into these handlers, what is open | Read first by whoever writes the spec |
| `src/CLAUDE.md` | The code rules and the Implementation Agent Rules | Loaded when an agent works on code; imported by `tests/CLAUDE.md` |
| `src/rag_advanced/` | The application package: the settings, the database, the commands `migrate` and `doctor`, and two applications, ingest and query; the pipeline mechanism is yapypl | The code of the four exercises |
| `src/rag_advanced/settings.py` | The settings models and their loader | Built from `settings.toml` by the `settings-from-toml` skill; shared by both applications |
| `src/rag_advanced/db/` | The one Weaviate client, opened with the connection from the settings, and the operations on the database built on it; the definition of the collection, its properties and what each holds, and its creation | The one place that knows the database; ingest, query, the setup and the doctor take it from here |
| `src/rag_advanced/migrate/` | The database setup; `main.py` holds its entry point, the command `migrate`: it creates a missing chunk collection from the definition in `db/`, leaves a matching one and never changes a differing one; `--recreate`, run by hand only, deletes the collection with its chunks and creates it anew | Run by `make migrate` and `make setup` before the first ingest |
| `src/rag_advanced/doctor/` | The doctor; `main.py` holds its entry point, the command `doctor`: it checks the settings, the secrets, Weaviate over REST and gRPC, and the state of the collection, and says what to run | Run by `make doctor` and at the end of `make setup`; changes nothing |
| `src/rag_advanced/ingest/` | The ingest application; `main.py` holds its entry point, the command `ingest` | Fills the Weaviate collection with the chunks of `data/` |
| `src/rag_advanced/ingest/ingest_pipeline/` | The yapypl handlers of ingest, each in the folder of its role (`feeder/`, `processors/<area>/`, `splitters/<area>/`, `collector/`) in a module named after it, and the messages they pass (`shared/messages/`); a handler that calls a model holds a strategy in `strategy/` beside its module: the interface, its factory and one module per implementation | A new step is a new handler in the folder of its role |
| `src/rag_advanced/query/` | The query application; `main.py` holds its entry point, the command `query`, which prints a report, and `create_query_strategies` and `create_query_pipeline` | Answers a question for an access level; `evals/` builds its pipeline with `create_query_strategies` and `create_query_pipeline` |
| `src/rag_advanced/query/query_pipeline/` | The yapypl handlers of query, laid out as `ingest_pipeline/`; the message of a request never splits, so there is no `splitters/`. `shared/query_request.py` checks a request and creates its first message, for the command and the eval | A new step is a new handler in the folder of its role |
| `tests/` | The tests; their folders mirror `src/rag_advanced/`; no `__init__.py`. Tests marked `integration` call OpenAI; tests marked `weaviate` need the local Weaviate and work on a collection of their own, `Test` + the collection of `settings.toml` | Run them with `uv run pytest`, which leaves out both markers |
