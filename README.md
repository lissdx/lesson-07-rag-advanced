# Lesson 07 RAG Advanced: the homework

The homework of Lesson 07 (RAG Advanced) of the DevOps Experts AI Engineer course: one production RAG pipeline over the NovaOps employee handbook and manager playbook, with an eval harness that proves every change. It is the retrieval core of the course's final project, the NovaOps internal assistant.

Status: done for the homework. Stages 1 to 11 are built and accepted; their specs are in [`.kiro/specs/`](.kiro/specs/). The comparison plan ran twice, on the first release (2026-12-02) and on the reworked pipeline (2026-12-04), and again with answer prompt 0.2.0. The results are in [`evals/RESULTS.md`](evals/RESULTS.md), the experiments between the two versions in [`evals/EXPERIMENTS.md`](evals/EXPERIMENTS.md), and the whole story, step by step, in [`docs/ENGINEERING_CASE_STUDY.md`](docs/ENGINEERING_CASE_STUDY.md). Where everything lives: [`docs/PROJECT_MAP.md`](docs/PROJECT_MAP.md).

## How it works

![The pipelines of version 1 and version 2](docs/images/pipeline-v1-v2.svg)

The lower half is the pipeline as it is now:

- **Ingest, step 1, `uv run ingest subjects`:** the nine subjects of `data/subjects.json` are embedded into the subject collection `NovaOpsSubject`.
- **Ingest, step 2, `uv run ingest chunks`:** each document is cut into chunks and every chunk is embedded; each chunk takes the subjects nearest to its own vector from `NovaOpsSubject`; the chunks are written into an empty collection, `NovaOpsChunk`.
- **Query, `uv run query`:** the question is embedded, optionally after rewriting; the planner takes its subjects by the same vector from `NovaOpsSubject`; the search is filtered by access level, subjects and dates; an LLM reranker keeps 3 of 10 candidates; the answer states every relevant fact with its source file.

## The web page

<p align="center">
  <img src="docs/images/web-page.png" width="500" alt="The web page: a manager's question, the cited answer with its sources, and the stage log of the runs">
</p>

The page asks the same query pipeline as `uv run query`: a question at an access level, then the cited answer with its sources, and below it the stage log, one row per step of the run as it ends, with its time. How to start it: [Development](#development).

## What it does

Measured on 41 labelled questions, three runs per configuration ([`evals/RESULTS.md`](evals/RESULTS.md)):

- **Finds the right documents:** every expected file reaches the answer model, in every run (Recall 1.00), while the subject filter searches about half of the chunks.
- **Answers from them, completely:** faithfulness 0.99, completeness 0.86 with answer prompt 0.2.0; 0.88 with `sentence_packing`, hybrid search or rewriting.
- **Keeps access:** no leak in 51 runs; in 36 runs audited chunk by chunk, not one manager chunk reached an employee question.
- **Calls no LLM to tag or to plan:** ingest makes embedding requests only; a question makes two LLM calls, the reranker and the answer, plus one for rewriting when it is on.
- **Refuses what it must:** every question with no answer in the documents, or none in the asked period, is refused.

## Known problems

- **The test set is easy for search.** Recall is at 1.00, so it cannot show what a lever of search is worth; harder questions are needed.
- **Answers still miss about one key fact in seven** (completeness 0.86); part of that is the judge, part is key facts a good answer may skip.
- **The `access` questions are answered, not refused,** with answer prompt 0.2.0: the answer gives what the `all` documents say. No manager text reaches it, but the refusal check counts no refusal.
- **Context relevance cannot see a wrong file:** it asks whether a chunk is on topic, not whether it holds the answer.
- **The reranker always keeps three chunks,** even when one holds the answer.
- **`sentence_packing` loses `TOPIC_HOME_OFFICE`:** its larger chunk joins two topics and loses the subject the planner picks.
- **The results file does not record the answer prompt,** so `evals.report` groups runs of the two prompt versions together; they are kept in separate folders.
- **The faithfulness judge marks some derived arithmetic as unsupported,** such as a severance cap worked out from the formula.
- **The thresholds were tuned on the test set itself:** the sector of 0.04 and both minimums of 2.
- **The subject vocabulary of the homework is uneven:** `company_culture_and_norms` is too broad, and `managing_people` follows the audience rather than a topic.

Not decided: which of `sentence_packing`, hybrid search and rewriting goes to production.

## The four exercises

1. **Assemble the pipeline.** `retrieve → filter → rerank → answer` over an index chunked the way the Lesson 06 study proved best: an access filter by access level that fails closed, a subject planner, a recency filter, a wide retrieve, a listwise LLM reranker and an answer in which every claim cites its source file. The assignment asks for an LLM subject planner; this project's planner picks the subjects of each search query by vector from the subject collection instead, because it measured better: recall 1.00 against 0.94, completeness 0.68 against 0.64, and no LLM call ([`evals/EXPERIMENTS.md`](evals/EXPERIMENTS.md), section 7).
2. **Prove it works.** A labelled test set in [`evals/eval_questions.jsonl`](evals/eval_questions.jsonl) with an `expected_source` per answerable question, covering single-fact, cross-source, access and unanswerable cases; an eval that scores each answer with three LLM judges (faithfulness, context relevance, completeness) and computes Recall@k and MRR; a baseline, then one tuning lever at a time.
3. **Hybrid search.** BM25 and vector search, each top-N, fused with reciprocal-rank fusion, with the access filter on both; measured with the eval of exercise 2.
4. **Query rewriting.** One LLM call turns a conversational or two-part question into focused search queries before retrieval; measured with the eval of exercise 2.

The course models are Amazon Nova; this project uses OpenAI models for embeddings and for every LLM call instead.

## Data

[`data/handbook/`](data/handbook/) and [`data/manager_playbook/`](data/manager_playbook/) are copied unchanged on 2026-12-01 from the course lab, `practice/lessons/lesson-07-rag-advanced/original/code/data/` in the course repository. Each document starts with frontmatter: `last_updated`, `corpus` and `audience` (`all` in the handbook, `manager` in the manager playbook).

## Evals

[`evals/eval_questions.jsonl`](evals/eval_questions.jsonl) is the test set of exercise 2, 41 questions, one JSON object per line. The course lab ships its question set as `data/eval_questions.jsonl`; here it lives in `evals/`, as the questions of the Lesson 06 study did. It holds:

- the 10 questions of the course lab, with the lab's fields: `id`, `access_level` (`employee` or `manager`; the lab calls it `audience`), `question`, `expect_refusal`, `key_facts` (what a complete answer states; the completeness judge checks them);
- the 14 questions of our Lesson 06 study, ids starting with `L6_`, with their key facts checked against the documents; the question how a manager prepares for a 1:1 is asked by an employee too, who must get a refusal;
- 3 new questions: a manager's promotion question, a conversational question and a two-part one for query rewriting;
- 3 questions of the category `recency`, ids starting with `RECENCY_`, for the recency filter: a period that holds the expected source; a period that leaves it out while no other readable document answers (a refusal); and the year 1900, which holds no document (a refusal);
- 6 narrow questions, ids starting with `NARROW_`, from `evals/experiments/data/eval_questions_narrow.jsonl` ([`evals/EXPERIMENTS.md`](evals/EXPERIMENTS.md), sections 6 and 7): four on the two subjects that no other question has, `hiring_and_onboarding` and `company_culture_and_norms`, and two on topics outside the vocabulary, the first update of an incident and the approval of Finance; `NARROW_CORE_HOURS` and `NARROW_FINANCE_APPROVAL` name every file that answers them, where their lines in that file name one;
- 5 topic questions, ids starting with `TOPIC_`, from `evals/experiments/data/eval_questions_topics.jsonl`, written from the documents for the subjects with the fewest questions: onboarding, hiring, pay and benefits, and recognition.

The two files in `evals/experiments/data/` stay as the record of where these questions came from.

Two fields are added to every question, and a third to the `recency` questions:

- `expected_source`: every file that answers the question, as `<corpus>/<file>`; empty when the right answer is a refusal. For a `single_fact` or `recency` question any one of the files is enough; for a `cross_source` question each file answers a part, and all are needed.
- `category`: `single_fact`, `cross_source`, `access` (the answer exists only in files the asker may not read), `unanswerable` (no file answers it) or `recency` (the answer depends on the period of `updated`).
- `updated`: only on a `recency` question, the period the eval puts into the question's request, as `updated` of a query request.

The eval checks every rule of the test set before any model call.

## Development

Prerequisites: uv, make, curl, and Docker with Compose v2, its daemon running. The web page in `src/ui/` needs Node.js 22.13 or later, with the npm it ships; it was checked with Node.js 26.0.0 and npm 11.12.1. Its server, in `src/rag_advanced/server/`, needs the optional extra `server` of `pyproject.toml`, Weaviate running with its filled chunk and subject collections, and the OpenAI key in `.env`.

The OpenAI API key comes from the environment variable `OPENAI_API_KEY`; before the first `make setup`, copy [`.env.example`](.env.example) to `.env` and fill it in. `.env` is never committed.

Run the commands from the repository root.

| Operation | Command |
| --- | --- |
| Bring the project into working order: install, start Weaviate, wait until it is ready, create the chunk collection, run the doctor on it | `make setup` |
| Say whether the project is ready to run, and what to run when it is not; changes nothing | `make doctor` (`uv run doctor chunks`) |
| Stop the local Weaviate; its data stays | `make weaviate-down` |
| Install the web page's packages from `src/ui/package-lock.json`; run it again when the lockfile changes | `make ui-setup` |
| Start the web page at `http://127.0.0.1:5173`; it answers through the server of `make dev-backend`, started in a terminal of its own, and stops when the port is taken | `make dev` |
| Type-check the web page and build it into `src/ui/dist/` | `make build` |
| Install the server's packages, the extra `server` (FastAPI, Uvicorn, HTTPX, the OpenTelemetry SDK); a later `uv sync` without the extra, such as the one of `make setup`, removes them | `make backend-setup` |
| Check the project with `doctor chunks` and `doctor subjects`, then, when both are ready, start the server at `http://127.0.0.1:9300` with the real pipeline, reloading on a change of its code, with Swagger UI at `http://127.0.0.1:9300/docs`; it stops when a check of `doctor` fails, the port is taken or the extra is missing | `make dev-backend` |
| Run the server's tests, which `uv run pytest` leaves out; no model call | `make test-backend` |
| Start the whole page in one terminal: Weaviate, then the server of `make dev-backend` (after `doctor`) and the page of `make dev`; Ctrl+C stops all of them, Weaviate included | `make start` |
| Stop what `make start` started, from another terminal, Weaviate included | `make stop` |
| Set up the environment | `uv sync` |
| Fill an empty chunk collection from `data/`: chunk and embed every document, take each chunk's subjects by vector from the subject collection, then insert all chunks into the empty collection; calls OpenAI (cost below) | `uv run ingest chunks --weaviate-collection <name>` |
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

To run the web page with real answers, in this order: Weaviate running, with its subject and chunk collections filled (`make setup`, then `uv run migrate subjects`, `uv run ingest subjects --weaviate-collection NovaOpsSubject` and `uv run ingest chunks --weaviate-collection NovaOpsChunk`, below); the OpenAI key in `.env`; the extra `server`, with `make backend-setup`; the server, with `make dev-backend` in one terminal, which runs `doctor chunks` and `doctor subjects` first and starts the server only when both are ready; the page, with `make dev` in another terminal; then `http://127.0.0.1:5173` in the browser. The page sends each question to `POST /api/query`, which the Vite dev server forwards to the server, and reads the run as Server-Sent Events: a stage as each step of the query pipeline ends, then the cited answer; the contract is documented in `src/rag_advanced/server/query/schemas.py`, its one owner. Each question asked in the page is a real run that calls OpenAI and costs money, as one request of `uv run query`: about USD 0.0016 to 0.0046 at the defaults, at the assumptions and the prices of the paragraph on `uv run query` below; the runs of the eval with answer prompt 0.2.0 measured about USD 0.0007 to 0.0008 per question, at about 170 reasoning tokens per call. The page serves one chat at a time: two questions that run at once, such as from two browser tabs, may mix their steps.

The production collections are named in `[weaviate.collections]` of `settings.toml`, one per kind: `NovaOpsChunk` under `chunks`, which query, the eval and the doctor read and nothing else changes, and `NovaOpsSubject` under `subjects`, the collection of the subject vocabulary. `migrate`, `ingest` and `doctor` take the kind as a required subcommand, `chunks` or `subjects`; `uv run migrate`, `uv run ingest` and `uv run doctor` without one are refused. `migrate`, `ingest`, `doctor` and the eval take the collection with `--weaviate-collection <name>`; without it, `migrate subjects` and `doctor subjects` use the production subject collection, and `migrate chunks`, `doctor chunks` and the eval the production chunk collection. `ingest chunks`, `ingest subjects` and `migrate <kind> --recreate` require it, so that nothing writes or deletes a collection that nobody named; when they name a production collection of either kind, they first ask "This is the production collection <name>. Are you sure? (yes/no)" and go on only after `yes`. Every ingest fills only an empty collection; to fill a collection again, `uv run migrate <kind> --recreate --weaviate-collection <name>` empties it first. An experiment, such as another chunking, gets a collection of its own: `uv run migrate chunks --weaviate-collection <name>` creates it, `uv run ingest chunks --weaviate-collection <name> ...` fills it, and it is kept, so later eval runs measure it with `--weaviate-collection <name>` without a new ingest.

`uv run ingest chunks` takes `--weaviate-collection`, `--source`, `--strategy` and the keys of the chosen strategy's table in `settings.toml`, and the two levers of the vector tagging, `--tagging-sector` and `--tagging-min-subjects`; a parameter left out keeps its value from `settings.toml`. It cuts each document into chunks and embeds every chunk; then the vector tagging searches the subject collection of `[weaviate.collections]` with each chunk's vector and gives the chunk the subjects within `tagging_sector` (0.04 by default) of the cosine similarity of its best subject, at least `tagging_min_subjects` (2 by default), so that a paragraph on a topic apart from its document's carries the subjects of its own text. A chunk collection filled before stage 11 carries the subjects of its documents until its refill. The subject collection is prepared first: `uv run migrate subjects`, then `uv run ingest subjects --weaviate-collection NovaOpsSubject`. `ingest chunks` runs only when the chunk collection matches the chunk definition and holds no chunk, and the subject collection matches the subject definition and holds subjects; it inserts the chunks only after every document has been chunked, embedded and tagged, and never deletes or replaces a chunk. A refill is `uv run migrate chunks --recreate --weaviate-collection <name>` first, then `uv run ingest chunks --weaviate-collection <name>`.

One run of `uv run ingest chunks` costs about USD 0.017 with the default `fixed_size` chunking and about USD 0.013 with `sentence_packing`. It makes no LLM call, only one `text-embedding-3-large` request per chunk: about 128,000 and 102,000 tokens, at USD 0.13 per 1M tokens, the price of `settings.toml`, checked on 2026-12-01. The figures assume 32 documents of 78,324 words, 1.3 tokens per word and, for `fixed_size`, 50 of every 250 words repeated; the searches of the subject collection run in the local Weaviate and cost nothing. The calculation is in "Cost" of [`.kiro/specs/stage-7-tagging-of-docshomework_briefmd/design.md`](.kiro/specs/stage-7-tagging-of-docshomework_briefmd/design.md).

`uv run ingest subjects` takes `--weaviate-collection` and `--source`, the subject file; a file left out is `subjects_source` of `[ingest.defaults]`, `data/subjects.json`. It runs only when the collection matches the subject definition and holds no subject: it fills only an empty subject collection, inserts the subjects only after every one has been embedded, and never deletes or replaces a subject. A refill is `uv run migrate subjects --recreate --weaviate-collection <name>` first, then `uv run ingest subjects --weaviate-collection <name>`. Each subject's vector is the embedding of "<name, underscores as spaces>: <description>", and its id is derived from its name, so a subject has the same id after every refill.

One run of `uv run ingest subjects` on `data/subjects.json` costs under USD 0.0001. It makes no LLM call, only one `text-embedding-3-large` request per subject: 9 requests of at most 20 tokens each, at USD 0.13 per 1M tokens, the price of `settings.toml`, checked on 2026-12-01.

`uv run query` takes one argument, the request, a JSON object:

- `question` and `access_level` (`employee` or `manager`, the keys of `[access]` in `settings.toml`) are required; a request without them, or with another access level, is refused with `access denied`;
- `id` names the request; left out, the query creates one;
- `updated` limits the search to the documents whose `last_updated` lies in a period: `{"from": "YYYY-MM-DD"}`, `{"to": "YYYY-MM-DD"}` or both, both ends included;
- `parameters` sets run parameters, the keys of `[query.defaults]`: `search` (`vector` or `hybrid`), `rewriting` (`true` or `false`), `rewriting_max_queries`, `planner_max_subjects` (`"all"` or a number), `planner_sector` (a number, 0 or more), `planner_min_subjects` (a whole number, 1 or more, not above a numeric `planner_max_subjects`), `retrieve_n` and `top_k`. A parameter left out keeps its value from `settings.toml`; any other name is refused with `invalid request`.

It runs only when the doctor's `collection` check would pass and the collection holds chunks, and the subject collection of `[weaviate.collections]` matches the subject definition and holds subjects, which `uv run migrate subjects` and `uv run ingest subjects --weaviate-collection NovaOpsSubject` prepare.

Query embeds each search query, then picks its subjects by that vector: it searches the subject collection over every subject it holds and keeps the subjects within `planner_sector` (0.04 by default) of the cosine similarity of the best one, filled up to at least `planner_min_subjects` (2 by default) in the order of similarity, at most `planner_max_subjects`; the report prints each with its similarity. A minimum above a numeric `planner_max_subjects` is refused, so the narrowest planner sets both: `"parameters": {"planner_max_subjects": 1, "planner_min_subjects": 1}`, or `--planner-max-subjects 1 --planner-min-subjects 1` in the eval. When the search finds no subject, the search query is searched without the subject filter. The subjects of the chunks must come from the same subject collection: a chunk collection whose subjects came from the LLM tagger, filled before stage 7, mixes the two methods until its refill, which offline cut 3 of 24 answerable questions ([`evals/EXPERIMENTS.md`](evals/EXPERIMENTS.md), section 6). A chunk collection filled before stage 11 gives every chunk the subjects of its document, which the subject filter of a question on a paragraph's own topic can miss (section 9).

One request costs about USD 0.0016 to 0.0046 at the defaults, and about USD 0.0032 to 0.0066 with the rewriting into five search queries and hybrid search. It makes `gpt-6-luna` calls: the rewriting when it is on at `reasoning_effort = "low"`, the reranking and the answer at `"medium"`, whose reasoning tokens are paid as output; and one `text-embedding-3-large` call per search query. The planning calls no model, and the searches of the subject collection run in the local Weaviate and cost nothing. The range assumes chunks of about 250 words at 1.3 tokens per word, 200 to 1,000 reasoning tokens per `"low"` call and 1,000 to 4,000 per `"medium"` call, and the prices of `settings.toml`, checked on 2026-12-01. The calculation is in "Cost" of [`.kiro/specs/stage-8-planning-of-docshomework_briefmd/design.md`](.kiro/specs/stage-8-planning-of-docshomework_briefmd/design.md), from the per-call figures of "Cost of one request" of [`.kiro/specs/stage-3-query-of-docshomework_briefmd/design.md`](.kiro/specs/stage-3-query-of-docshomework_briefmd/design.md).

`uv run python -m evals.main` runs the test set `runs` times (3 by default) with one set of run parameters, on the production collection or the one given with `--weaviate-collection`. It takes the run parameters of `[query.defaults]` as `--search`, `--rewriting` / `--no-rewriting`, `--rewriting-max-queries`, `--planner-max-subjects`, `--planner-sector`, `--planner-min-subjects`, `--retrieve-n` and `--top-k`, and the keys of `[evals.defaults]` as `--questions`, `--results` and `--runs`; `--help` lists them. Before any model call it checks the subject collection as query does. Each question runs through the query pipeline of `uv run query`; an answerable question is then scored with Recall@k and MRR and by three judges (faithfulness, context relevance, completeness), a refusal question by the refusal check, and every chunk is checked for the access level. A failed question is recorded and the run goes on. Each run prints a summary and saves one results file in `evals/results/`, named by its UTC start; the eval exits with 1 when a run found a chunk outside the asker's groups. `uv run python -m evals.report` reads the results files, groups the runs into configurations and prints Markdown tables with the mean and the spread of each metric; `--compare` compares the configurations of two files, also on the questions without a repair.

One run of the eval costs about USD 0.79 to 2.58 at the defaults, and about USD 0.86 to 2.66 with the rewriting into five search queries and hybrid search. It makes the calls of query for each of the 41 questions, then `gpt-6.1-terra` calls at `reasoning_effort = "medium"`: three judge calls per answerable question (35) and one refusal check per refusal question (6), whose reasoning tokens are paid as output. The range assumes the query figures above, 1,000 to 4,000 reasoning tokens per judge call, three kept chunks of about 345 tokens, and the prices of `settings.toml`, checked on 2026-12-02; each 1,000 reasoning tokens more per judge call add about USD 0.56 to a run. The results files record the real tokens of each model: at the same prices, the run of the 30 questions before stage 9 in `evals/experiments/results-healthy-index/2026-12-04T06-12-23Z.json` spent tokens worth about USD 0.13, far below the range, because its reasoning tokens were; at as many tokens per request and per judge call, a run of the 41 questions comes to about USD 0.18. With answer prompt 0.2.0 the answers are longer, and the measured runs of the 41 questions cost about USD 0.21 each. The results file names the planning step by its method, its subject collection and its sector, such as `vector: NovaOpsSubject, sector 0.04`, so the report keeps its runs apart from those of the LLM planner; it records the fingerprint of the test set too, so the report keeps the runs of the 30 questions apart from those of the 41 and does not compare them. The calculation is in "Cost" of [`.kiro/specs/stage-9-questions-of-docshomework_briefmd/design.md`](.kiro/specs/stage-9-questions-of-docshomework_briefmd/design.md), from "Cost" of [`.kiro/specs/stage-8-planning-of-docshomework_briefmd/design.md`](.kiro/specs/stage-8-planning-of-docshomework_briefmd/design.md) and [`.kiro/specs/stage-4-eval-of-docshomework_briefmd/design.md`](.kiro/specs/stage-4-eval-of-docshomework_briefmd/design.md).

The settings module is built from `settings.toml` by the `settings-from-toml` skill in [`.agents/skills/settings-from-toml/`](.agents/skills/settings-from-toml/), linked for Claude Code from `.claude/skills/`.

Pipelines are built on [yapypl](https://github.com/lissdx/yapypl), taken from its tag `v0.1.0` (see `[tool.uv.sources]` in [`pyproject.toml`](pyproject.toml)).
