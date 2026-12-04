# Lesson 07 RAG Advanced: the homework

The homework of Lesson 07 (RAG Advanced) of the DevOps Experts AI Engineer course: one production RAG pipeline over the NovaOps employee handbook and manager playbook, with an eval harness that proves every change. It is the retrieval core of the course's final project, the NovaOps internal assistant.

Status: stages 1 to 3 (setup, ingest, query) are built and accepted. Stage 4, the eval, is built; its paid steps, the integration tests of its judges and the eval runs of the comparison plan, have not run yet, so `evals/RESULTS.md`, written from those runs, does not exist yet. The specs of the stages are in [`.kiro/specs/`](.kiro/specs/). Where everything lives: [`docs/PROJECT_MAP.md`](docs/PROJECT_MAP.md).

## The four exercises

1. **Assemble the pipeline.** `retrieve → filter → rerank → answer` over an index chunked the way the Lesson 06 study proved best: an access filter by access level that fails closed, a subject planner, a recency filter, a wide retrieve, a listwise LLM reranker and an answer in which every claim cites its source file. The assignment asks for an LLM subject planner; this project's planner picks the subjects of each search query by vector from the subject collection instead, because it measured better: recall 1.00 against 0.94, completeness 0.68 against 0.64, and no LLM call ([`evals/EXPERIMENTS.md`](evals/EXPERIMENTS.md), section 7).
2. **Prove it works.** A labelled test set in [`evals/eval_questions.jsonl`](evals/eval_questions.jsonl) with an `expected_source` per answerable question, covering single-fact, cross-source, access and unanswerable cases; an eval that scores each answer with three LLM judges (faithfulness, context relevance, completeness) and computes Recall@k and MRR; a baseline, then one tuning lever at a time.
3. **Hybrid search.** BM25 and vector search, each top-N, fused with reciprocal-rank fusion, with the access filter on both; measured with the eval of exercise 2.
4. **Query rewriting.** One LLM call turns a conversational or two-part question into focused search queries before retrieval; measured with the eval of exercise 2.

The course models are Amazon Nova; this project uses OpenAI models for embeddings and for every LLM call instead.

## Data

[`data/handbook/`](data/handbook/) and [`data/manager_playbook/`](data/manager_playbook/) are copied unchanged on 2026-12-01 from the course lab, `practice/lessons/lesson-07-rag-advanced/original/code/data/` in the course repository. Each document starts with frontmatter: `last_updated`, `corpus` and `audience` (`all` in the handbook, `manager` in the manager playbook).

## Evals

[`evals/eval_questions.jsonl`](evals/eval_questions.jsonl) is the test set of exercise 2, 30 questions, one JSON object per line. The course lab ships its question set as `data/eval_questions.jsonl`; here it lives in `evals/`, as the questions of the Lesson 06 study did. It holds:

- the 10 questions of the course lab, with the lab's fields: `id`, `access_level` (`employee` or `manager`; the lab calls it `audience`), `question`, `expect_refusal`, `key_facts` (what a complete answer states; the completeness judge checks them);
- the 14 questions of our Lesson 06 study, ids starting with `L6_`, with their key facts checked against the documents; the question how a manager prepares for a 1:1 is asked by an employee too, who must get a refusal;
- 3 new questions: a manager's promotion question, a conversational question and a two-part one for query rewriting;
- 3 questions of the category `recency`, ids starting with `RECENCY_`, for the recency filter: a period that holds the expected source; a period that leaves it out while no other readable document answers (a refusal); and the year 1900, which holds no document (a refusal).

Two fields are added to every question, and a third to the `recency` questions:

- `expected_source`: every file that answers the question, as `<corpus>/<file>`; empty when the right answer is a refusal. For a `single_fact` or `recency` question any one of the files is enough; for a `cross_source` question each file answers a part, and all are needed.
- `category`: `single_fact`, `cross_source`, `access` (the answer exists only in files the asker may not read), `unanswerable` (no file answers it) or `recency` (the answer depends on the period of `updated`).
- `updated`: only on a `recency` question, the period the eval puts into the question's request, as `updated` of a query request.

The eval checks every rule of the test set before any model call.

## Development

Prerequisites: uv, make, curl, and Docker with Compose v2, its daemon running.

The OpenAI API key comes from the environment variable `OPENAI_API_KEY`; before the first `make setup`, copy [`.env.example`](.env.example) to `.env` and fill it in. `.env` is never committed.

Run the commands from the repository root.

| Operation | Command |
| --- | --- |
| Bring the project into working order: install, start Weaviate, wait until it is ready, create the chunk collection, run the doctor on it | `make setup` |
| Say whether the project is ready to run, and what to run when it is not; changes nothing | `make doctor` (`uv run doctor chunks`) |
| Stop the local Weaviate; its data stays | `make weaviate-down` |
| Set up the environment | `uv sync` |
| Fill an empty chunk collection from `data/`: chunk and embed every document, take its subjects by vector from the subject collection, then insert all chunks into the empty collection; calls OpenAI (cost below) | `uv run ingest chunks --weaviate-collection <name>` |
| Ingest with the other chunking strategy, other values of its keys, or other levers of the vector tagging; `uv run ingest chunks --help` lists the parameters | `uv run ingest chunks --weaviate-collection <name> --strategy sentence_packing`, `... --chunk-size 300`, `... --tagging-sector 0.06` |
| Fill an empty subject collection from `data/subjects.json`, or from another subject file: embed every subject, then insert them; calls OpenAI (cost below) | `uv run ingest subjects --weaviate-collection <name>`, `... --source <file>` |
| Create the collection of an experiment, before its ingest | `uv run migrate chunks --weaviate-collection <name>` |
| Create the production subject collection, empty, or a test or experiment one; `uv run ingest subjects` fills it | `uv run migrate subjects`, `uv run migrate subjects --weaviate-collection <name>` |
| Check another chunk collection than the production one, or a subject collection | `uv run doctor chunks --weaviate-collection <name>`, `uv run doctor subjects` |
| Answer one question for an access level and print a report: the answer with its citations, the sources, and how they were found; calls OpenAI (cost below) | `uv run query '{"question": "How do promotions work?", "access_level": "employee"}'` |
| Query in a period of `last_updated`, with other run parameters | `uv run query '{"question": "How do I get one of my reports promoted?", "access_level": "manager", "updated": {"from": "2025-01-01"}, "parameters": {"search": "hybrid", "rewriting": true}}'` |
| Run the eval: the test set `runs` times with one set of run parameters, a summary and a results file per run; calls OpenAI (cost below) | `uv run python -m evals.main`, `uv run python -m evals.main --top-k 5` |
| Print the tables of the saved results files, or compare the configurations of two of them; no model call | `uv run python -m evals.report`, `uv run python -m evals.report --compare <file> <file>` |
| Run the tests | `uv run pytest` |
| Run the tests against the local Weaviate, on a collection of their own; no model call | `uv run pytest -m weaviate` |
| Run the integration tests, which call OpenAI | `uv run pytest -m integration` |

The production collections are named in `[weaviate.collections]` of `settings.toml`, one per kind: `NovaOpsChunk` under `chunks`, which query, the eval and the doctor read and nothing else changes, and `NovaOpsSubject` under `subjects`, the collection of the subject vocabulary. `migrate`, `ingest` and `doctor` take the kind as a required subcommand, `chunks` or `subjects`; `uv run migrate`, `uv run ingest` and `uv run doctor` without one are refused. `migrate`, `ingest`, `doctor` and the eval take the collection with `--weaviate-collection <name>`; without it, `migrate subjects` and `doctor subjects` use the production subject collection, and `migrate chunks`, `doctor chunks` and the eval the production chunk collection. `ingest chunks`, `ingest subjects` and `migrate <kind> --recreate` require it, so that nothing writes or deletes a collection that nobody named; when they name a production collection of either kind, they first ask "This is the production collection <name>. Are you sure? (yes/no)" and go on only after `yes`. Every ingest fills only an empty collection; to fill a collection again, `uv run migrate <kind> --recreate --weaviate-collection <name>` empties it first. An experiment, such as another chunking, gets a collection of its own: `uv run migrate chunks --weaviate-collection <name>` creates it, `uv run ingest chunks --weaviate-collection <name> ...` fills it, and it is kept, so later eval runs measure it with `--weaviate-collection <name>` without a new ingest.

`uv run ingest chunks` takes `--weaviate-collection`, `--source`, `--strategy` and the keys of the chosen strategy's table in `settings.toml`, and the two levers of the vector tagging, `--tagging-sector` and `--tagging-min-subjects`; a parameter left out keeps its value from `settings.toml`. It cuts each document into chunks and embeds every chunk; then the vector tagging takes the mean of the document's chunk vectors, each normalized, searches the subject collection of `[weaviate.collections]` with it, and gives the document the subjects within `tagging_sector` (0.04 by default) of the cosine similarity of its best subject, at least `tagging_min_subjects` (3 by default); every chunk carries its document's subjects. The subject collection is prepared first: `uv run migrate subjects`, then `uv run ingest subjects --weaviate-collection NovaOpsSubject`. `ingest chunks` runs only when the chunk collection matches the chunk definition and holds no chunk, and the subject collection matches the subject definition and holds subjects; it inserts the chunks only after every document has been chunked, embedded and tagged, and never deletes or replaces a chunk. A refill is `uv run migrate chunks --recreate --weaviate-collection <name>` first, then `uv run ingest chunks --weaviate-collection <name>`.

One run of `uv run ingest chunks` costs about USD 0.017 with the default `fixed_size` chunking and about USD 0.013 with `sentence_packing`. It makes no LLM call, only one `text-embedding-3-large` request per chunk: about 128,000 and 102,000 tokens, at USD 0.13 per 1M tokens, the price of `settings.toml`, checked on 2026-12-01. The figures assume 32 documents of 78,324 words, 1.3 tokens per word and, for `fixed_size`, 50 of every 250 words repeated; the searches of the subject collection run in the local Weaviate and cost nothing. The calculation is in "Cost" of [`.kiro/specs/stage-7-tagging-of-docshomework_briefmd/design.md`](.kiro/specs/stage-7-tagging-of-docshomework_briefmd/design.md).

`uv run ingest subjects` takes `--weaviate-collection` and `--source`, the subject file; a file left out is `subjects_source` of `[ingest.defaults]`, `data/subjects.json`. It runs only when the collection matches the subject definition and holds no subject: it fills only an empty subject collection, inserts the subjects only after every one has been embedded, and never deletes or replaces a subject. A refill is `uv run migrate subjects --recreate --weaviate-collection <name>` first, then `uv run ingest subjects --weaviate-collection <name>`. Each subject's vector is the embedding of "<name, underscores as spaces>: <description>", and its id is derived from its name, so a subject has the same id after every refill.

One run of `uv run ingest subjects` on `data/subjects.json` costs under USD 0.0001. It makes no LLM call, only one `text-embedding-3-large` request per subject: 9 requests of at most 20 tokens each, at USD 0.13 per 1M tokens, the price of `settings.toml`, checked on 2026-12-01.

`uv run query` takes one argument, the request, a JSON object:

- `question` and `access_level` (`employee` or `manager`, the keys of `[access]` in `settings.toml`) are required; a request without them, or with another access level, is refused with `access denied`;
- `id` names the request; left out, the query creates one;
- `updated` limits the search to the documents whose `last_updated` lies in a period: `{"from": "YYYY-MM-DD"}`, `{"to": "YYYY-MM-DD"}` or both, both ends included;
- `parameters` sets run parameters, the keys of `[query.defaults]`: `search` (`vector` or `hybrid`), `rewriting` (`true` or `false`), `rewriting_max_queries`, `planner_max_subjects` (`"all"` or a number), `planner_sector` (a number, 0 or more), `retrieve_n` and `top_k`. A parameter left out keeps its value from `settings.toml`; any other name is refused with `invalid request`.

It runs only when the doctor's `collection` check would pass and the collection holds chunks, and the subject collection of `[weaviate.collections]` matches the subject definition and holds subjects, which `uv run migrate subjects` and `uv run ingest subjects --weaviate-collection NovaOpsSubject` prepare.

Query embeds each search query, then picks its subjects by that vector: it searches the subject collection over every subject it holds and keeps the subjects within `planner_sector` (0.04 by default) of the cosine similarity of the best one, at most `planner_max_subjects`, with no minimum; the report prints each with its similarity. When the search finds no subject, the search query is searched without the subject filter. The subjects of the chunks must come from the same subject collection: a chunk collection whose subjects came from the LLM tagger, filled before stage 7, mixes the two methods until its refill, which offline cut 3 of 24 answerable questions ([`evals/EXPERIMENTS.md`](evals/EXPERIMENTS.md), section 6).

One request costs about USD 0.0016 to 0.0046 at the defaults, and about USD 0.0032 to 0.0066 with the rewriting into five search queries and hybrid search. It makes `gpt-6-luna` calls: the rewriting when it is on at `reasoning_effort = "low"`, the reranking and the answer at `"medium"`, whose reasoning tokens are paid as output; and one `text-embedding-3-large` call per search query. The planning calls no model, and the searches of the subject collection run in the local Weaviate and cost nothing. The range assumes chunks of about 250 words at 1.3 tokens per word, 200 to 1,000 reasoning tokens per `"low"` call and 1,000 to 4,000 per `"medium"` call, and the prices of `settings.toml`, checked on 2026-12-01. The calculation is in "Cost" of [`.kiro/specs/stage-8-planning-of-docshomework_briefmd/design.md`](.kiro/specs/stage-8-planning-of-docshomework_briefmd/design.md), from the per-call figures of "Cost of one request" of [`.kiro/specs/stage-3-query-of-docshomework_briefmd/design.md`](.kiro/specs/stage-3-query-of-docshomework_briefmd/design.md).

`uv run python -m evals.main` runs the test set `runs` times (3 by default) with one set of run parameters, on the production collection or the one given with `--weaviate-collection`. It takes the run parameters of `[query.defaults]` as `--search`, `--rewriting` / `--no-rewriting`, `--rewriting-max-queries`, `--planner-max-subjects`, `--planner-sector`, `--retrieve-n` and `--top-k`, and the keys of `[evals.defaults]` as `--questions`, `--results` and `--runs`; `--help` lists them. Before any model call it checks the subject collection as query does. Each question runs through the query pipeline of `uv run query`; an answerable question is then scored with Recall@k and MRR and by three judges (faithfulness, context relevance, completeness), a refusal question by the refusal check, and every chunk is checked for the access level. A failed question is recorded and the run goes on. Each run prints a summary and saves one results file in `evals/results/`, named by its UTC start; the eval exits with 1 when a run found a chunk outside the asker's groups. `uv run python -m evals.report` reads the results files, groups the runs into configurations and prints Markdown tables with the mean and the spread of each metric; `--compare` compares the configurations of two files, also on the questions without a repair.

One run of the eval costs about USD 0.56 to 1.82 at the defaults, and about USD 0.61 to 1.88 with the rewriting into five search queries and hybrid search. It makes the calls of query for each of the 30 questions, then `gpt-6.1-terra` calls at `reasoning_effort = "medium"`: three judge calls per answerable question (24) and one refusal check per refusal question (6), whose reasoning tokens are paid as output. The range assumes the query figures above, 1,000 to 4,000 reasoning tokens per judge call, three kept chunks of about 345 tokens, and the prices of `settings.toml`, checked on 2026-12-02; each 1,000 reasoning tokens more per judge call add about USD 0.39 to a run. The results files record the real tokens of each model: at the same prices, a run of the vector planner in `evals/experiments/results-healthy-index/2026-12-03T09-29-24Z.json` spent tokens worth about USD 0.13, far below the range, because its reasoning tokens were. The results file names the planning step by its method, its subject collection and its sector, such as `vector: NovaOpsSubject, sector 0.04`, so the report keeps its runs apart from those of the LLM planner. The calculation is in "Cost" of [`.kiro/specs/stage-8-planning-of-docshomework_briefmd/design.md`](.kiro/specs/stage-8-planning-of-docshomework_briefmd/design.md), from "Cost" of [`.kiro/specs/stage-4-eval-of-docshomework_briefmd/design.md`](.kiro/specs/stage-4-eval-of-docshomework_briefmd/design.md).

The settings module is built from `settings.toml` by the `settings-from-toml` skill in [`.agents/skills/settings-from-toml/`](.agents/skills/settings-from-toml/), linked for Claude Code from `.claude/skills/`.

Pipelines are built on [yapypl](https://github.com/lissdx/yapypl), taken from its tag `v0.1.0` (see `[tool.uv.sources]` in [`pyproject.toml`](pyproject.toml)).
