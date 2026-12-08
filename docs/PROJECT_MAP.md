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
│   ├── steering/
│   │   ├── specs-from-stages.md
│   │   └── implementation-rules.md
│   └── specs/
├── devenv/
│   └── docker/
│       └── compose.yaml
├── scripts/
│   ├── start.sh
│   ├── stop.sh
│   └── weaviate-ready.sh
├── data/
│   ├── handbook/
│   ├── manager_playbook/
│   └── subjects.json
├── evals/
│   ├── CLAUDE.md
│   ├── __init__.py
│   ├── eval_questions.jsonl
│   ├── results/
│   ├── RESULTS.md
│   ├── EXPERIMENTS.md
│   ├── experiments/
│   ├── main.py
│   ├── report.py
│   ├── question_set.py
│   ├── results_file.py
│   ├── run_summary.py
│   ├── token_counting.py
│   ├── eval_pipeline/
│   │   ├── feeder/
│   │   │   └── eval_question_feeder_handler.py
│   │   └── collector/
│   │       └── eval_answer_collector_handler.py
│   ├── scoring/
│   │   ├── retrieval_scoring.py
│   │   └── access_checking.py
│   └── judging/
│       ├── verdicts.py
│       ├── judge_results.py
│       ├── faithfulness/
│       │   ├── faithfulness_judge.py
│       │   └── strategy/
│       ├── context_relevance/
│       │   ├── context_relevance_judge.py
│       │   └── strategy/
│       ├── completeness/
│       │   ├── completeness_judge.py
│       │   └── strategy/
│       └── refusal/
│           ├── refusal_checker.py
│           └── strategy/
├── docs/
│   ├── PROJECT_MAP.md
│   ├── HOMEWORK_BRIEF.md
│   ├── UI_BRIEF.md
│   ├── ENGINEERING_CASE_STUDY.md
│   └── ui-stages/
│       ├── ui-stage-1-repository-preparation.md
│       ├── ui-stage-2-frontend-foundation.md
│       ├── ui-stage-3-chat-on-a-stand-in.md
│       ├── ui-stage-4-stage-log-on-a-stand-in.md
│       ├── ui-stage-5-server-with-sample-data.md
│       └── ui-stage-6-real-answers.md
├── src/
│   ├── CLAUDE.md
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
│   │       ├── query/
│   │       │   ├── query-contract.ts
│   │       │   └── query-server-client.ts
│   │       ├── runtime/
│   │       │   ├── query-runtime-provider.tsx
│   │       │   ├── access-level-run-config.ts
│   │       │   └── stage-log-state.ts
│   │       ├── components/
│   │       │   ├── access-level-select.tsx
│   │       │   ├── stage-log.tsx
│   │       │   ├── assistant-ui/
│   │       │   │   └── elements/
│   │       │   │       ├── thread.aui.tsx
│   │       │   │       ├── markdown-text.tsx
│   │       │   │       ├── sources.aui.tsx
│   │       │   │       └── tooltip-icon-button.tsx
│   │       │   └── ui/
│   │       │       ├── badge.tsx
│   │       │       ├── button.tsx
│   │       │       ├── label.tsx
│   │       │       ├── scroll-area.tsx
│   │       │       ├── select.tsx
│   │       │       └── tooltip.tsx
│   │       ├── hooks/
│   │       │   └── use-copy-to-clipboard.ts
│   │       └── lib/
│   │           └── utils.ts
│   └── rag_advanced/
│       ├── __init__.py
│       ├── settings.py
│       ├── db/
│       │   ├── collection_definition.py
│       │   ├── weaviate_database.py
│       │   ├── chunk_database.py
│       │   ├── subject_database.py
│       │   ├── collection_guard.py
│       │   └── collection_hints.py
│       ├── migrate/
│       │   └── main.py
│       ├── doctor/
│       │   └── main.py
│       ├── ingest/
│       │   ├── main.py
│       │   └── ingest_pipeline/
│       │       ├── feeder/
│       │       │   ├── corpus_feeder_handler.py
│       │       │   └── subject_file_feeder_handler.py
│       │       ├── processors/
│       │       │   ├── chunking/
│       │       │   │   ├── chunking_processor_handler.py
│       │       │   │   ├── subject_chunking_processor_handler.py
│       │       │   │   └── strategy/
│       │       │   ├── embedding/
│       │       │   │   ├── embedding_processor_handler.py
│       │       │   │   ├── subject_embedding_processor_handler.py
│       │       │   │   └── strategy/
│       │       │   └── tagging/
│       │       │       └── subject_tagging_processor_handler.py
│       │       ├── splitters/
│       │       │   └── exploding/
│       │       │       ├── chunk_exploding_splitter_handler.py
│       │       │       └── subject_chunk_exploding_splitter_handler.py
│       │       ├── collector/
│       │       │   ├── chunk_insertion_collector_handler.py
│       │       │   └── subject_insertion_collector_handler.py
│       │       └── shared/messages/
│       ├── query/
│       │   ├── main.py
│       │   └── query_pipeline/
│       │       ├── feeder/
│       │       │   └── question_feeder_handler.py
│       │       ├── processors/
│       │       │   ├── rewriting/
│       │       │   │   ├── query_rewriting_processor_handler.py
│       │       │   │   └── strategy/
│       │       │   ├── query_embedding/
│       │       │   │   ├── query_embedding_processor_handler.py
│       │       │   │   └── strategy/
│       │       │   ├── planning/
│       │       │   │   └── subject_planning_processor_handler.py
│       │       │   ├── retrieval/
│       │       │   │   ├── retrieval_processor_handler.py
│       │       │   │   └── strategy/
│       │       │   ├── reranking/
│       │       │   │   ├── reranking_processor_handler.py
│       │       │   │   └── strategy/
│       │       │   ├── answering/
│       │       │   │   ├── answering_processor_handler.py
│       │       │   │   └── strategy/
│       │       │   └── citation/
│       │       │       └── citation_processor_handler.py
│       │       ├── collector/
│       │       │   └── cited_answer_collector_handler.py
│       │       └── shared/
│       │           ├── query_request.py
│       │           └── messages/
│       └── server/
│           ├── __init__.py
│           ├── main.py
│           └── query/
│               ├── __init__.py
│               ├── schemas.py
│               ├── router.py
│               ├── query_execution.py
│               ├── pipeline_query_execution.py
│               ├── query_resources.py
│               └── run_step_span_processor.py
└── tests/
    ├── CLAUDE.md
    ├── db/
    ├── migrate/
    ├── doctor/
    ├── ingest/
    ├── query/
    ├── server/
    │   ├── conftest.py
    │   └── query/
    └── evals/
        └── conftest.py
```

| Path | Holds | Purpose |
| --- | --- | --- |
| `README.md` | What the project is, the four exercises, where the data comes from and the development commands | Entry point for a person or an agent |
| `CLAUDE.md` | How an agent works here: names, which hold for every language except those marked as the Python code's; uv, no model calls, secrets, git | Loaded by Claude Code in a session started here |
| `Makefile` | The developer's commands: `setup`, which brings the project into working order, its steps `bootstrap`, `weaviate-up`, `weaviate-ready`, `migrate` and `doctor`, and `weaviate-down`; `migrate` and `doctor` run with the subcommand `chunks`, on the production chunk collection; the frontend's `ui-setup`, `dev` and `build`, which work on the npm project in `src/ui/`; and the server's `backend-setup`, which installs the extra `server`, `dev-backend`, which runs `doctor chunks` and `doctor subjects` and, when both are ready, starts the server at `BACKEND_HOST` and `BACKEND_PORT`, `127.0.0.1:9300`, and `test-backend`, which runs its tests; the last two install nothing and stop when the extra is missing; and `start` and `stop`, which start Weaviate, the server and the page in one terminal and stop all of them | Prepare the project and check that it is ready, before ingest; install, run and build the web page; install, run and test the server; start and stop the whole page |
| `pyproject.toml` | The Python package, its dependencies, the optional extra `server` (FastAPI with `fastapi dev`, Uvicorn and HTTPX, without FastAPI Cloud's command; `opentelemetry-api` and `opentelemetry-sdk`, which the server imports to read the pipeline's trace), `[tool.fastapi]`, the entry point of the server's app, and the pytest settings, whose `pythonpath` lets the tests import `evals` and whose `--ignore=tests/server` keeps `uv run pytest` from importing the server's tests | Install and run everything with `uv`; the commands and the eval do not need the extra |
| `settings.toml` | The non-secret settings of ingest (with `subjects_source` of `[ingest.defaults]`, the subject file of `ingest subjects`, and `tagging_sector` and `tagging_min_subjects`, the levers of the vector tagging of `ingest chunks`), query (with `planner_sector` and `planner_min_subjects` of `[query.defaults]`, the levers of the vector planner) and the eval (with the models of its judges), the empty `[migrate.defaults]` and `[doctor.defaults]`, and the shared access groups, embedding model, Weaviate connection and `[weaviate.collections]`, the names of the production collections keyed by the kind | The only list of settings and values; the settings module is built from it |
| `uv.lock` | The exact versions of the dependencies | Written by `uv`; keeps every install the same |
| `.python-version` | The Python version of the project | Read by `uv` to pick the interpreter |
| `.gitignore` | What git does not track: the IDE, secrets, the environment, caches, local vector stores, and the frontend's npm packages and TypeScript build info | Keeps `.env`, `.venv` and `node_modules/` out of git |
| `.env.example` | The names of the secrets, without values | Copied to `.env`, which holds the real key |
| `.agents/skills/settings-from-toml/` | The skill that builds the settings module and its tests from `settings.toml` | Run after every change to `settings.toml`; read by Codex |
| `.claude/skills/settings-from-toml` | A link to the same skill | Lets Claude Code find it |
| `.kiro/steering/` | The rules Kiro reads before it writes a spec, a design or code: `specs-from-stages.md`, how a spec is written from one UI stage; `implementation-rules.md`, the Implementation Agent Rules, the same text as in `src/CLAUDE.md` | Read by Spec Builder and every Kiro agent; a change to a rule is made in both copies |
| `.kiro/specs/` | The specs, one folder per stage, each with `requirements.md`, `design.md` and `tasks.md`: the homework specs, `stage-<N>-…/`, written from `docs/HOMEWORK_BRIEF.md`; and the UI specs, `ui-stage-<N>-<name>/`, each written from its stage document by the rules of `.kiro/steering/specs-from-stages.md` | The rules the code follows; read a stage's spec before building or changing it |
| `devenv/docker/compose.yaml` | The local stack for development: one Weaviate node, ports bound to `127.0.0.1` | Start it before ingest and query |
| `scripts/` | Operational scripts that `src/` does not import; `weaviate-ready.sh` waits until the local Weaviate answers ready; `start.sh` starts Weaviate, `dev-backend` and `dev` and, when it ends, stops all of them; `stop.sh` asks it to end | Run by the `Makefile` |
| `data/handbook/`, `data/manager_playbook/` | The NovaOps corpus, copied from the course lab, with frontmatter per document | What the pipeline ingests and retrieves from |
| `data/subjects.json` | The subject vocabulary: the name and a short description of each of the nine subjects, from the course lab | The one vocabulary; what `ingest subjects` fills an empty subject collection from, by default. `ingest chunks` takes the subjects of each chunk from that collection, and query takes the subjects of each search query from it, both by vector |
| `evals/` | The test set, the eval that runs the query pipeline over it with the three judges and Recall@k/MRR, and the eval results; the code is the package `evals`, run from the root as `uv run python -m evals.main` (the command `eval`) and `uv run python -m evals.report` (the command `eval-report`), outside `[project.scripts]` | Proves each change with numbers (exercises 2–4) |
| `evals/CLAUDE.md` | An import of `src/CLAUDE.md` | The code rules hold for the eval code too |
| `evals/eval_questions.jsonl` | The labelled test set: the course lab's questions, our Lesson 06 questions and new ones, each with its expected source files and category; the `recency` questions with their `updated` | What the eval runs |
| `evals/main.py`, `evals/report.py` | The two commands: the eval, which runs the test set and saves one results file per run, and the report, which prints the tables and comparisons of the saved files | Run by hand; the eval calls OpenAI, the report does not |
| `evals/question_set.py`, `results_file.py`, `run_summary.py`, `token_counting.py` | The check of the test set; the one owner of the results file's form; the metrics and the summary of a run; the tokens of each model, counted by a response hook of the OpenAI client | Parts of the eval, each with one job |
| `evals/eval_pipeline/` | The eval's feeder of one question and collector of its final message, yapypl handlers of the query pipeline | The eval runs the same processors as `query` |
| `evals/scoring/` | Recall@k, MRR, the drop-out points and the access check, in code | Scores that call no model |
| `evals/judging/` | The three judges and the refusal check, each with its strategy in `strategy/` beside it: the interface, its factory and the OpenAI implementation | The scores that a model gives; tests replace the strategies with stubs |
| `evals/results/` | One JSON file per run, named by its UTC start, with its configuration, tokens and everything per question; a new run lands here. `v1/` holds the comparison plan of the first release, `v2/prompt-0.1.0/` and `v2/prompt-0.2.0/` the comparison plan of the reworked pipeline with each answer prompt, one plan per folder | Kept in git; the tables and `RESULTS.md` are read from them, one folder at a time |
| `evals/RESULTS.md` | The comparisons of exercises 2–4, written from `evals/report.py`, naming the results files of each configuration | The answer of the homework, with numbers |
| `evals/EXPERIMENTS.md` | The experiments after the comparison plan: the broken vector index, plain retrieval, tag stability, naive RAG against the pipeline, the vector planner | Read with `RESULTS.md`; it corrects its chunking conclusion |
| `evals/experiments/` | The scripts, data, reports and results files of the experiments in `EXPERIMENTS.md`, with the session's working notes; in `data/`, `eval_questions_narrow.jsonl` and `eval_questions_topics.jsonl`, the record of where the narrow and topic questions of the test set came from | Kept for history: to check or rerun an experiment; not part of the application or of the eval |
| `docs/PROJECT_MAP.md` | This map | Where everything lives |
| `docs/HOMEWORK_BRIEF.md` | What the homework asks, what is decided and where, why the code is cut into these handlers, what is open | Read first by whoever writes the spec |
| `docs/UI_BRIEF.md` | The web page of the RAG: why it is built, the screen and the happy path, how the page, the server and the query pipeline work together, where each part lives, the stack, the look, the UI stages and the open questions | The background of every UI stage; read first by whoever writes a UI spec |
| `docs/ui-stages/` | One stage document per UI stage, `ui-stage-<N>-<name>.md`, numbered in the order of the roadmap in `docs/UI_BRIEF.md` | The one source of a UI spec's requirements; its "Done when" is the spec's acceptance |
| `docs/ENGINEERING_CASE_STUDY.md` | The story of the work: the first release, the two root causes, the vector planner and its results | For readers outside the project, such as course mates |
| `src/CLAUDE.md` | The project rules of the Python code and the Implementation Agent Rules, which hold for all code | Loaded when an agent works on a file under `src/`; imported by `tests/CLAUDE.md` and `evals/CLAUDE.md` |
| `src/ui/` | The frontend, an npm project of its own: Vite, React, TypeScript, Tailwind CSS 4, the shadcn/ui infrastructure, assistant-ui and `eventsource-parser`; today the chat on the server's runs of the query pipeline with the stage log below it: a question with its access level, the running indicator, the numbered run of the question in the log, its steps one by one as the server's stream brings them, then the cited answer, or "Run N failed" and a short error in the chat; the log keeps every run of the page, at most 500 lines. The Vite dev server forwards `/api` to the server at `127.0.0.1:9300` | The web page over the query pipeline, built in the UI stages; `make ui-setup`, `make dev` and `make build` work on it |
| `src/ui/CLAUDE.md` | The rules of the frontend: TypeScript and React, reuse, boundaries, pinned dependencies, the current stage only | Loaded by Claude Code when an agent works on a file under `src/ui/` |
| `src/ui/package.json`, `package-lock.json`, `.npmrc` | The page's packages at exact versions, their resolution, and `save-exact=true`, which keeps every install exact | `make ui-setup` installs from the lockfile with `npm ci` |
| `src/ui/index.html`, `vite.config.ts`, `tsconfig.json`, `tsconfig.app.json`, `tsconfig.node.json` | The page's HTML with its title; the Vite configuration with Tailwind's plugin, the `@` alias, the dev server's address, `127.0.0.1:5173`, strict port, and the proxy of `/api` to the server, `http://127.0.0.1:9300`; the TypeScript configuration | From Vite's `react-ts` template; the one place of the dev server's address; the proxy's target is also the address of `make dev-backend` in the `Makefile`, each naming the other |
| `src/ui/components.json` | The shadcn/ui configuration: style, CSS file, aliases, and the `@assistant-ui` registry | Read by the shadcn/ui CLI when a stage adds a component |
| `src/ui/src/main.tsx`, `App.tsx` | The entry module and the page: the heading, the chat and the stage log, inside the runtime's provider | What the browser runs |
| `src/ui/src/index.css` | The CSS entry point: Tailwind CSS, the animations, shadcn/ui's CSS, the theme, the mapping of the variables to Tailwind's colours | Imported by `main.tsx` |
| `src/ui/src/intellij-light-theme.css` | The page's colours: values of the `intellij-light` palette of Kiro Crew at revision `d8aee993243489b4cbfb5fa4b91151dfbf39d7d3` (Apache-2.0), mapped to shadcn/ui's variables | The one owner of the page's colour values |
| `src/ui/src/query/` | `query-contract.ts`, the contract of one query: the two access levels and the default, `employee`, the request, the answer, a step, and the reports of a run to its listener (start, note, step, end, and failure, for a run that fails after its start); `query-server-client.ts`, the server client: one `fetch` of `POST /api/query` per question, its stream read with `eventsource-parser`, each event passed on as it arrives with no check of its content or order (start, note and stage as reports, answer as the end report and the answer), and a failure (an error status, an error event, a lost connection, a stream closed without the answer) reported to the log when the run's start was passed on, then thrown as a short message for the chat | The run and the answer of a question; the server client is the one module of the page that knows the server's events |
| `src/ui/src/runtime/` | `query-runtime-provider.tsx`, the runtime: assistant-ui's `LocalRuntime`, which owns the messages, with a `ChatModelAdapter` that passes the newest question and its access level to the server client, with the stage log's `dispatch` as the listener of the run's reports, and returns the answer as text and document sources, or the failure as the message's error; `stage-log-state.ts`, the state of the stage log, owned by the provider with `useReducer`: the runs of the page apart from the messages, numbered by the starts since the page opened, each closed by an end or a failure, at most 500 lines, the oldest runs dropped whole, read with `useStageLog()`; `access-level-run-config.ts`, how the access level travels with a run, in `RunConfig.custom` | The one module that imports the server client, and the one owner of the stage log's runs |
| `src/ui/src/components/` | `access-level-select.tsx`, the access-level selector, in the composer's action row; `stage-log.tsx`, the stage log below the chat: each run of the page with its start line, its note, one row per step with its duration, and its end line, or "Run N failed" in the theme's destructive colour, in a scroll area; `assistant-ui/elements/`, assistant-ui's components from its registry: `thread.aui.tsx`, the Thread, trimmed to this page's chat, with the sources list below each answer, `markdown-text.tsx`, `sources.aui.tsx` and `tooltip-icon-button.tsx`; `ui/`, the shadcn/ui components they use: `badge`, `button`, `label`, `scroll-area`, `select`, `tooltip` | The chat and the stage log; the supplied components installed with the shadcn/ui CLI from the registries of `components.json`, the Thread and `sources` then trimmed |
| `src/ui/src/hooks/` | `use-copy-to-clipboard.ts`, from assistant-ui's registry | The copy button of a code block in the Markdown text |
| `src/ui/src/lib/utils.ts` | `cn`, the class-merging helper of shadcn/ui | Used by the installed components |
| `src/rag_advanced/` | The application package: the settings, the database, the commands `migrate` and `doctor`, two applications, ingest and query, and the FastAPI server of the page; the pipeline mechanism is yapypl | The code of the four exercises, and the backend of the web page |
| `src/rag_advanced/settings.py` | The settings models and their loader | Built from `settings.toml` by the `settings-from-toml` skill; shared by both applications |
| `src/rag_advanced/db/` | `collection_definition.py`, the kinds of collection (`chunks`, `subjects`) with the definition of each, its properties and what each holds, and the collection state; `weaviate_database.py`, `WeaviateDatabase`, the one Weaviate client, opened with the connection from the settings, the check, creation and deletion of a collection of either kind, and the insert and the count that both kinds use; `chunk_database.py`, `ChunkDatabase`, built on it, which inserts, counts and searches chunks and never deletes or replaces one; `subject_database.py`, `SubjectDatabase`, built on it, which inserts and counts subjects, each with the id derived from its name, searches them by vector for the vector tagging of ingest and the vector planner of query, and never deletes or replaces one; `collection_guard.py`, the required `--weaviate-collection` and the question asked before a production collection is changed, and `collection_hints.py`, what the commands say to run for a missing, differing, empty, already filled or incomplete collection | The one place that knows the database; ingest, query, the eval, the setup and the doctor take it from here |
| `src/rag_advanced/migrate/` | The database setup; `main.py` holds its entry point, the command `migrate`, with the required subcommand `chunks` or `subjects`: it creates a missing collection of that kind from its definition in `db/`, leaves a matching one and never changes a differing one; `--weaviate-collection` names another collection than the production one of the kind; `--recreate`, run by hand only and only with `--weaviate-collection`, deletes the collection with what it holds and creates it anew, after a `yes` for a production collection | `make migrate` and `make setup` run `migrate chunks` before the first ingest; by hand for the subject collection and for the collection of an experiment |
| `src/rag_advanced/doctor/` | The doctor; `main.py` holds its entry point, the command `doctor`, with the required subcommand `chunks` or `subjects`: it checks the settings, the secrets, Weaviate over REST and gRPC, and the state of the collection of that kind, the production one or the one of `--weaviate-collection`, and says what to run | `make doctor` and the end of `make setup` run `doctor chunks`; by hand for the subject collection; changes nothing |
| `src/rag_advanced/ingest/` | The ingest application; `main.py` holds its entry point, the command `ingest`, with the required subcommand `chunks` or `subjects`; each needs `--weaviate-collection` and, for a production collection, a `yes`. `ingest chunks` fills only an empty chunk collection, with each chunk's subjects taken by vector from the subject collection; `ingest subjects` fills only an empty subject collection | Fills a chunk collection with the chunks of `data/`, or a subject collection with the subjects of `data/subjects.json` |
| `src/rag_advanced/ingest/ingest_pipeline/` | The yapypl handlers of both pipelines of ingest, chunks and subjects, each in the folder of its role (`feeder/`, `processors/<area>/`, `splitters/<area>/`, `collector/`) in a module named after it, and the messages they pass (`shared/messages/`); a handler that calls a model holds a strategy in `strategy/` beside its module: the interface, its factory and one module per implementation. The chunk pipeline runs chunking, embedding, the vector tagging (`processors/tagging/`, which calls no model and has no strategy), the splitter and the collector | A new step is a new handler in the folder of its role |
| `src/rag_advanced/query/` | The query application; `main.py` holds its entry point, the command `query`, which prints a report, and `check_subject_collection`, `create_query_strategies` and `create_query_pipeline` | Answers a question for an access level; `evals/` checks the subject collection and builds its pipeline with the same three |
| `src/rag_advanced/query/query_pipeline/` | The yapypl handlers of query, laid out as `ingest_pipeline/`; the message of a request never splits, so there is no `splitters/`. The pipeline runs the rewriting when it is on, the query embedding, the vector planner (`processors/planning/`, which calls no model and has no strategy: it picks the subjects of each search query by its vector from the subject collection), the retrieval, the reranking, the answering and the citation. `shared/query_request.py` checks a request and creates its first message, for the command, the eval and the server | A new step is a new handler in the folder of its role |
| `src/rag_advanced/server/` | The FastAPI server, installed with the extra `server`: `main.py`, the app, whose lifespan reads `settings.toml` and checks `[access]`, installs the span processor, opens the query resources and the task group of the runs once and closes them when the server stops, and `GET /health`; `query/schemas.py`, the HTTP/SSE contract, its one owner: the request, the refusal (422, `{"detail": …}`) and the events `start`, `note` (a run may send none), `stage`, `answer` and `error`, named by their field `type`, with their order and their terminal events in its docstring; `query/router.py`, `POST /api/query`: the request checked by the schema, then by `check_query_request`, passed to the query execution, its events streamed as Server-Sent Events, an exception turned into the error event; `query/query_execution.py`, `QueryExecution`, the boundary between the transport and what runs a query; `query/pipeline_query_execution.py`, `PipelineQueryExecution`, one run of the query pipeline per request, built with the query application's functions: the start, a stage as each step ends, the cited answer; `query/query_resources.py`, `open_query_resources`, the OpenAI client, the Weaviate connections, the strategies and the subject count, opened once, with no collection check; `query/run_step_span_processor.py`, `RunStepSpanProcessor`, on the global tracer provider, which turns each processor call span of yapypl's trace into a stage of the run it observes, one run at a time: two overlapping runs may mix their steps (`docs/UI_BRIEF.md`, OQ-3). It makes no start checks of its own. OpenAPI at `/openapi.json`, Swagger UI at `/docs` | The server of the page; `make dev-backend` runs `doctor chunks` and `doctor subjects`, then starts it at `127.0.0.1:9300` |
| `tests/` | The tests; their folders mirror `src/rag_advanced/`, and `tests/evals/` mirrors `evals/`, with a `conftest.py` whose fixtures create final messages and run results; no `__init__.py`. Tests marked `integration` call OpenAI; tests marked `weaviate` need the local Weaviate and work on collections of their own, `Test` + a collection of `[weaviate.collections]`. `tests/server/` holds the server's tests, with `TestClient` and tests that serve the app with Uvicorn on a free loopback port and check that each stage arrives as it ends and that `/health` answers during a run; its `conftest.py` holds the test doubles of the strategies, the subject collection and the query resources, so no server test opens a resource, needs an OpenAI key or a running Weaviate, or calls a model | Run them with `uv run pytest`, which leaves out both markers and does not import `tests/server/`; `make test-backend` runs the server's tests |
