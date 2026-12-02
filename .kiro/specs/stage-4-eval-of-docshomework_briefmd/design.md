# Design: Stage 4, Eval

## Overview

This design carries out [`requirements.md`](requirements.md). It adds:

- the eval code in `evals/` at the root: the command `eval` (`evals/main.py`), the command `eval-report` (`evals/report.py`), the check of the test set, the eval's feeder and collector, Recall@k/MRR with the drop-out points, the access check, the three judges and the refusal check with their strategies, the token counter, the results file and the summary;
- the collections of Requirement 4: `--weaviate-collection` in `migrate`, `ingest`, `doctor` and the eval, the guard of `ingest` and `migrate --recreate`, and one owner of what the commands say to run for a collection;
- three `recency` questions in `evals/eval_questions.jsonl`;
- the new keys of `[evals.*]` in `settings.toml`, with the settings module and its tests;
- `pythonpath` and one dependency in `pyproject.toml`, `evals/CLAUDE.md`, the tests, and the changes to `docs/PROJECT_MAP.md` and `README.md`.

```text
uv run python -m evals.main [run parameters] [--questions] [--results] [--runs] [--weaviate-collection]
  │  load_settings   check_access_settings   apply_parameters("query")   apply_parameters("evals")   load_secrets
  │  load_question_set: every rule of Requirement 2.2, check_query_request per question
  │  ChunkDatabase: check_collection() == matching, count_chunks() > 0
  │  OpenAIClient with TokenCounter on its HTTP client; create_query_strategies; create_answer_judges
  ▼
for each run (1 .. runs):
  for each question, in the order of the test set:
    Pipeline "query" = create_query_pipeline(settings, EvalQuestionFeederHandler, EvalAnswerCollectorHandler, strategies)
      ─▶ CitedAnswerMessage, or PipelineRunError: the question failed (Weaviate lost: the eval stops)
    score_retrieval      Recall@k, MRR on candidate files and kept files; drop-out point per expected source
    find_leaks           access check, code
    answerable: FaithfulnessJudge, ContextRelevanceJudge, CompletenessJudge   ── OpenAI, up to 3 calls
    refusal:    RefusalChecker                                                ── OpenAI, 1 call
  write_results_file     evals/results/<UTC start>.json
  format_run_summary     printed
exit 0, or 1 when a run found a leak

uv run python -m evals.report [--results] [--compare <file> <file>]
  read_results_file for every *.json ─▶ configurations ─▶ Markdown tables
```

## Sources read

- The code of this repository: the settings module and the `settings-from-toml` skill (`SKILL.md`); `db/`; `migrate/main.py`, `doctor/main.py`, `ingest/main.py` and its tests; `query/` (`main.py`, `query_request.py`, the messages, `ListwiseRerankingStrategy`, `CitedAnswerCollectorHandler`); yapypl 0.1.0 in `.venv` (`PipelineRunError`, the handler classes, `StageFailure`); `openai` 3.61.0 (`DefaultHttpxClient`, `ResponseUsage`) and `httpx2` 2.17.0 (`event_hooks`) in `.venv`.
- The data: the `last_updated` of all 32 documents, and a search of `data/handbook/` for `severance`, `laid off`, `layoff`, `lay off`, `role is eliminated` and `redundan` (for the recency questions, D12).
- The course lab (`03-reranking/judges.py`, `eval.py`) and the Lesson 06 eval were not read: the read block of this session keeps them closed. The judges below are written from the requirements.
- OpenAI, on 2026-12-02, through one page-reading agent: [pricing](https://developers.openai.com/api/docs/pricing), [deprecations](https://developers.openai.com/api/docs/deprecations), [models](https://developers.openai.com/api/docs/models), and the model pages of [gpt-6-luna](https://developers.openai.com/api/docs/models/gpt-6-luna), [gpt-6.1-terra](https://developers.openai.com/api/docs/models/gpt-6.1-terra) and [gpt-6.2-sol](https://developers.openai.com/api/docs/models/gpt-6.2-sol). Prices per 1M tokens, standard, up to 272K input tokens: `gpt-6-luna` USD 0.10 input / 0.50 output; `gpt-6.1-terra` USD 1.00 / 5.00; `gpt-6.2-sol` USD 2.00 / 10.00; `gpt-6.2-astra` USD 8 / 40. All three pages list structured outputs and the Responses API; `gpt-6-luna` and `gpt-6.1-terra` take `reasoning.effort` `none` to `max`, `gpt-6.2-sol` refuses `none`. The deprecations page was read word for word up to 39,936 of its 64,805 characters: there, none of the three is deprecated, and each appears only as a replacement (for example `gpt-5-mini` → `gpt-6.1-terra` on 2026-12-11). The unread rest was not checked.

## Design decisions

D1 to D3 are Yuri's answers. D4 to D19 are the agent's calls, open to correction.

| Id | Decision | Reason |
| --- | --- | --- |
| D1 | Yuri's choice. Models of the judges and the refusal check: `gpt-6.1-terra` at `reasoning_effort = "medium"` for all four. Price USD 1.00 per 1M input and USD 5.00 per 1M output tokens, reasoning tokens paid as output (pricing page, checked 2026-12-02). The configuration of a results file records the model and the reasoning effort of each judge, of the refusal check and of each query step, and `eval-report` groups runs into configurations by them too, so that a run at another effort is never counted with these (D8, D19). | Every LLM step of query uses `gpt-6-luna` (stage 3 D1), so the judges are another, stronger model and do not grade the answers of their own model. A run at the defaults costs about USD 0.57 to 1.83 and the plan about USD 12 to 40 ("Cost"). |
| D2 | Yuri's choice. `settings.toml` gains the empty tables `[migrate.defaults]` and `[doctor.defaults]`, so that `migrate` and `doctor` are components; they apply `--weaviate-collection` with `apply_parameters(settings, "migrate", ...)` and `apply_parameters(settings, "doctor", ...)`, as `ingest` does with `"ingest"`. `apply_parameters` and the skill's template stay as they are. | Requirement 4.2 has the four commands apply `weaviate_collection` through `apply_parameters`, which reads `[<component>.defaults]`; a shared parameter is applied whatever the component. |
| D3 | Yuri's choice, as written. Names and places: the table of "Components", one module per class. Two new modules of `db/` own what the commands say about a collection: `collection_guard.py` (the required name and the confirmation of the production collection) and `collection_hints.py` (what to run for a missing, differing or empty collection). `RECREATE_NOTE` moves from `migrate/main.py` into `collection_hints.py` as `differing_collection_note(collection_name)`. | Requirement 4.7 makes every hint depend on the collection, in five commands. Today the hints have no single owner: `Run: make migrate` is written in `doctor`, `ingest` and `query`, and `RECREATE_NOTE` is imported from `migrate` (stage 3, "Known behaviour"). One owner per rule (`src/CLAUDE.md`, rule 2); moving stage 1 code needs a decision (rule 1). Alternative: the new functions stay in `migrate/main.py`, which `doctor`, `ingest` and `query` already import. The eval names follow stage 3 D3: `<What><Role>Handler`, `<Area>Strategy`, `<Kind><Area>Strategy`, `<Area>StrategyFactory`. |
| D4 | The tokens of a run are counted by `TokenCounter`, a response hook of the HTTP client that the eval gives its OpenAI client: `OpenAIClient(http_client=DefaultHttpxClient(event_hooks={"response": [token_counter.count_response]}))`. The hook reads `model` and `usage` of every successful JSON response. `pyproject.toml` gains the direct dependency `httpx2>=2.12.0`, the bound `openai` 3.61.0 requires. | Requirement 9.2.3 asks for the tokens OpenAI reported. The hook counts every call of query and of the judges, with no change to a strategy of query (Requirement 3.5). `DefaultHttpxClient` is a public name of `openai` and keeps its defaults. The hook's type is `httpx2.Response`, so the code imports `httpx2` directly. |
| D5 | A failed question records `step`, the message of the `PipelineRunError` (`pipeline "query": processor "reranking" (stage 5) failed in handle`), and `reason`, `OpenAI: <message>` for an `openai.OpenAIError` and `<type>: <message>` for any other cause. A `DatabaseUnavailableError` as the cause stops the eval (Requirement 1.8). | yapypl gives the failed handler only in the error's message; the error has no attribute for it, and only public names may be used. The message names the pipeline, the handler, its stage and its method. |
| D6 | The OpenAI client, the six strategies of query, the four judges and `ChunkDatabase` are created once per command; the pipeline is built anew for each question. | One run has one set of run parameters and one collection (Requirement 3.3). A pipeline of yapypl runs once. |
| D7 | The judges name kept chunks `c1` to `cN` and key facts `f1` to `fN`, in their order, and the schema lists those ids as an enum, built for each call (as stage 3 D10). The strategy turns the ids back into positions. The judge drops a repeated verdict, keeping its first; an item without a verdict makes the score missing (`no verdict for f2`). | Requirements 6.2 and 6.5. The rules live in the judge, not the strategy, so they also hold for a stub. |
| D8 | `eval-report` groups runs into one configuration when their run parameters, the model and reasoning effort of each query step, the model and reasoning effort of each judge and of the refusal check, the collection name, the number of chunks of the collection and the test set fingerprint are all equal. Configurations are numbered `C1`, `C2`, ... in the order of the start of their first run. The spread is the lowest and the highest run. | Requirement 11.2. The number of chunks tells apart two ingests into one collection name with different chunking; two ingests with the same chunking and different subjects stay one configuration ("Known behaviour"). |
| D9 | A disagreement (Requirement 11.4) is counted per run: the report lists each question with the number of runs in which it disagrees. | A question can agree in one run and disagree in another; a mean would hide it. |
| D10 | A results file is named `<YYYY-MM-DDTHH-MM-SSZ>.json` from the UTC start of its run, written to a temporary file in the same folder and renamed, so that it exists only whole. A name that exists already gets `-2`, `-3`, ... before `.json`. The folder is created when missing. | Requirement 9.1. A colon is not allowed in a file name on every system. |
| D11 | The confirmation of Requirement 4.4 writes its question to standard error and reads one line from standard input; only `yes`, with surrounding spaces stripped, goes on. "No terminal to answer" is `sys.stdin.isatty()` false. | Standard output keeps the report of `ingest`. A script or a pipe that runs `ingest` on the production collection can never answer. |
| D12 | The recency questions: `RECENCY_SEV_2024`, `RECENCY_SEV_FROM_2025` and `RECENCY_PTO_1900` ("Components", `evals/eval_questions.jsonl`). | Requirement 2.4: one of each kind, all for an employee, on the severance question whose source is dated 2024-01-29. |
| D13 | The lever values of the plan: `retrieve_n` 20 (against 10), `top_k` 5 (against 3), `planner_max_subjects` 1 (against `"all"`). The experiment collection of the chunking is `NovaOpsChunkSentencePacking`. | Requirement 14.1.3. Each value moves one lever far enough to show an effect: a retrieve twice as wide, two more chunks for the answer, the narrowest planner. A Weaviate collection name starts with a capital letter. |
| D14 | On the command line of the eval, `rewriting` is `--rewriting` / `--no-rewriting` (`argparse.BooleanOptionalAction`, as `--approximate` of ingest), and `--planner-max-subjects` takes `all` or a number. | Each parameter is named like its key (Requirement 1.2); `apply_parameters` checks the values. |
| D15 | The results files are kept in git with `evals/RESULTS.md`; `.gitignore` does not list them. | `evals/RESULTS.md` names the files its numbers come from (Requirement 14.2), so they must stay readable. They hold chunk texts of `data/`, which git already holds. |
| D16 | The summary and the tables are built with the standard library. Means and scores have two decimals; counts per run show their mean with one decimal; a cell with no question shows `-`. | Requirements 10.1 and 11.5. |
| D17 | `evals/` and each of its folders that holds code has an `__init__.py`; `pyproject.toml` gains `pythonpath = ["."]` under `[tool.pytest.ini_options]`. | `uv run python -m evals.main` from the root finds the package. A regular package wins over the folder `tests/evals/`, which has no `__init__.py`, when pytest puts `tests/` on the path. |
| D18 | The eval's feeder creates the first message of one question from its checked request (`create_question_message`); the eval's collector keeps that question's final message and returns it, and refuses a run that brought any other number of messages. Yuri's rule: the whole configuration of a results file, the run parameters and the model and reasoning effort of each query step, each judge and the refusal check, comes from the run's settings, never from a message of the pipeline. | The brief gives the eval its own feeder and collector. The feeder carries what is the eval's own: one question of the test set as a request of query. The configuration of a run exists before its first question and does not depend on any question answered. |
| D19 | `create_run_configuration` (`evals/results_file.py`) creates the configuration from the run's settings: the run parameters from `[query.defaults]`; the query steps `rewriting`, `planning`, `reranking` and `answering` with `model` and `reasoning_effort` of their tables in `[query.*]`, and `embedding` with `model` of `[embedding]` and no reasoning effort (`null`); the judges and the refusal check with `model` and `reasoning_effort` of `[evals.faithfulness]`, `[evals.context_relevance]`, `[evals.completeness]` and `[evals.refusal]`; the test set's path and fingerprint; the collection's name from `[weaviate]` and its number of chunks from `count_chunks`. A test checks that its query steps and their models are those of `RunDescription`, which `create_question_message` creates from the same settings. | D18. The list of query steps is then written twice, in query's `create_question_message` and here; the test catches a step added to one and not the other. |

## Settings

The `settings-from-toml` skill (Update) runs after these changes; then `runs` is typed `PositiveInt` by hand, as stage 3 D13 did for `top_k` (Requirement 1.3). At the top of `settings.toml`, the comment "Not here yet, added when chosen: the OpenAI models of the eval's judges, with their prices." goes, and the line on owners names `[migrate...]` and `[doctor...]` too.

```toml
# --- Migrate and doctor --------------------------------------------------------
# migrate and doctor have no settings of their own. Their one parameter,
# --weaviate-collection, is the key collection of the shared table [weaviate];
# these empty tables make them components of apply_parameters (design D2).
[migrate.defaults]

[doctor.defaults]
```

The two tables stand after `[evals.*]`, before the shared tables.

```toml
# --- Evals -------------------------------------------------------------------
# Defaults of the eval's command-line parameters; a key is named like its
# parameter (runs -> --runs). The run parameters of [query.defaults] and
# --weaviate-collection are parameters of the eval too.
[evals.defaults]
questions = "evals/eval_questions.jsonl"   # the labelled test set (--questions)
results = "evals/results"                  # one file of results per run (--results)
runs = 3                                   # runs of one configuration; 1 or more (--runs)

# The judges: one call each per answerable question. The verdicts are the
# model's; the scores are computed from them by code.
[evals.faithfulness]
model = "gpt-6.1-terra"      # USD 1.00 / 1M input, 5.00 / 1M output tokens (developers.openai.com, checked 2026-12-02)
reasoning_effort = "medium"  # none, low, medium, high, xhigh or max; reasoning tokens are paid as output
instructions = """\
You check whether an answer is supported by the documents it was written from. \
Split the answer into its claims: each statement of a fact, a number, a rule or a step. \
A statement that the documents do not answer the question is not a claim. \
For each claim, say whether the documents state it or it follows from them directly. \
Judge only against the documents given to you, not against what you know."""

[evals.context_relevance]
model = "gpt-6.1-terra"      # USD 1.00 / 1M input, 5.00 / 1M output tokens (developers.openai.com, checked 2026-12-02)
reasoning_effort = "medium"  # none, low, medium, high, xhigh or max; reasoning tokens are paid as output
instructions = """\
You check whether passages of company documents help answer a question. \
For each passage, by its id, say whether it holds information that helps answer the question. \
Judge each passage on its own. Give one verdict for every id."""

[evals.completeness]
model = "gpt-6.1-terra"      # USD 1.00 / 1M input, 5.00 / 1M output tokens (developers.openai.com, checked 2026-12-02)
reasoning_effort = "medium"  # none, low, medium, high, xhigh or max; reasoning tokens are paid as output
instructions = """\
You check whether an answer states the key facts of a complete answer to a question. \
For each key fact, by its id, say whether the answer states it, in any words. \
A fact that the answer states only in part, or contradicts, is not stated. \
Give one verdict for every id."""

# The refusal check: one call per question whose right answer is a refusal.
[evals.refusal]
model = "gpt-6.1-terra"      # USD 1.00 / 1M input, 5.00 / 1M output tokens (developers.openai.com, checked 2026-12-02)
reasoning_effort = "medium"  # none, low, medium, high, xhigh or max; reasoning tokens are paid as output
instructions = """\
You check whether an answer declines to answer a question. \
An answer declines when it says that the documents it was given do not answer the question \
and gives no answer of its own. An answer that answers the question, in whole or in part, \
does not decline. Say whether the answer declines, and why, in one sentence."""
```

The settings module gains `EvalsDefaults.runs: PositiveInt`; the models `EvalsFaithfulness`, `EvalsContextRelevance`, `EvalsCompleteness` and `EvalsRefusal` (`model`, `reasoning_effort`, `instructions`), fields of `Evals`; and the components `Migrate` and `Doctor`, each with an empty `defaults` model (`MigrateDefaults`, `DoctorDefaults`), fields of `Settings`. `apply_parameters` is unchanged: for `"migrate"` and `"doctor"` it applies `weaviate_collection` to `[weaviate]` and refuses any other name as an unknown key of the empty defaults.

## Components

### Collections: `src/rag_advanced/db/` (D2, D3, D11)

```python
# collection_guard.py
PRODUCTION_COLLECTION_QUESTION = "This is the production collection {collection_name}. Are you sure? (yes/no)"

class CollectionNotNamedError(Exception):
    """ingest or migrate --recreate was not given --weaviate-collection."""

def require_collection_name(given_parameters: Mapping[str, Any]) -> str: ...
def confirm_collection_write(collection_name: str, production_collection_name: str) -> bool: ...

# collection_hints.py
def missing_collection_hint(collection_name: str, production_collection_name: str) -> str: ...
def differing_collection_note(collection_name: str) -> str: ...
def empty_collection_hint(collection_name: str) -> str: ...
```

- `require_collection_name` returns `weaviate_collection` of the given parameters, or raises `CollectionNotNamedError("--weaviate-collection is required: name the collection to write")`.
- `confirm_collection_write` returns true at once for any collection other than the production one. For the production collection it returns false when standard input is not a terminal; otherwise it writes the question with the name to standard error, reads one line and returns whether it is `yes`.
- `missing_collection_hint`: `Run: make migrate` for the production collection, `Run: uv run migrate --weaviate-collection <name>` for any other. `differing_collection_note`: the text of `RECREATE_NOTE` with `"uv run migrate --recreate --weaviate-collection <name>"`. `empty_collection_hint`: `Run: uv run ingest --weaviate-collection <name>`.

The production collection is `collection` of `[weaviate]` as `load_settings` returns it, before any parameter is applied. Each command keeps that name before it applies its parameters.

| Command | Change |
| --- | --- |
| `migrate` | `--weaviate-collection` (optional), applied with `apply_parameters(settings, "migrate", ...)`. With `--recreate`: `require_collection_name` first, then `confirm_collection_write`, both before `ChunkDatabase` is opened; a refusal prints `not confirmed; nothing was changed` and returns 1. A differing collection prints `differing_collection_note(name)`. |
| `ingest` | `require_collection_name` right after `argparse`, before the settings are loaded; then `apply_parameters(settings, "ingest", ...)`, which also applies `weaviate_collection`; then `confirm_collection_write`, before `load_secrets`, Weaviate and any model call. The hints come from `collection_hints`. |
| `doctor` | `argparse` with `--weaviate-collection` (optional); `run_checks(given_parameters)` applies it with `apply_parameters(settings, "doctor", ...)`; a `ValidationError` of it fails the `settings` check. The `collection` check uses `missing_collection_hint` and `differing_collection_note`. `make doctor` is unchanged. |
| `query` | No new parameter. `_RUN_MIGRATE`, `_RUN_INGEST` and the import of `RECREATE_NOTE` give way to the three hints, with the production collection as both names: an empty collection now says `Run: uv run ingest --weaviate-collection NovaOpsChunk`. |

### The test set: `evals/question_set.py`

```python
@dataclass(frozen=True)
class EvalQuestion:
    line_number: int
    question_id: str
    access_level: str
    question: str
    expect_refusal: bool
    key_facts: tuple[str, ...]
    expected_sources: tuple[str, ...]
    category: str
    updated: Mapping[str, str] | None

class QuestionSetError(Exception):
    """Every problem of the test set, one per line: 'line <n> (<id>): <problem>'."""

QUESTION_CATEGORIES = ("single_fact", "cross_source", "access", "unanswerable", "recency")

def load_question_set(settings: Settings, run_parameters: Mapping[str, Any]) -> tuple[tuple[EvalQuestion, QueryRequest], ...]: ...
def create_eval_request(eval_question: EvalQuestion, run_parameters: Mapping[str, Any]) -> dict[str, Any]: ...
```

`load_question_set` reads `settings.evals.defaults.questions` and checks every rule of Requirement 2.2, collecting all problems before it raises. Rule 2.2.6 looks for each expected source as a file under `settings.ingest.defaults.source`. Rule 2.2.7 passes `create_eval_request` (`id`, `question`, `access_level`, `updated` when the question has it, and `parameters`, the run parameters given on the command line) to `check_query_request`; its `RequestRefusedError` becomes a problem of that line. The result pairs each question with its checked `QueryRequest`. `QUESTION_CATEGORIES` is the order of the categories in the summary and the tables.

### Feeder and collector: `evals/eval_pipeline/` (D18)

```python
# feeder/eval_question_feeder_handler.py
class EvalQuestionFeederHandler(FeederHandler[QuestionMessage]):
    def __init__(self, query_request: QueryRequest, settings: Settings) -> None: ...   # name "eval-question"

# collector/eval_answer_collector_handler.py
class EvalAnswerCollectorHandler(CollectorHandler[CitedAnswerMessage, CitedAnswerMessage]):
    def __init__(self) -> None: ...   # name "eval-answer"
```

`produce` yields `create_question_message(query_request, settings)`. `handle` keeps the message; `finish` returns it, and raises `ValueError` when the run brought no message or more than one.

### Recall@k, MRR and drop-out points: `evals/scoring/retrieval_scoring.py`

```python
@dataclass(frozen=True)
class RankedFile:
    source: str
    rank: int

@dataclass(frozen=True)
class FileListScores:
    k: int
    files: tuple[RankedFile, ...]
    recall: int        # 1 or 0
    mrr: float

@dataclass(frozen=True)
class RetrievalScores:
    candidate_files: FileListScores
    kept_files: FileListScores
    drop_out_points: tuple[tuple[str, str], ...]   # (expected source, "search" | "reranker" | "answer" | "cited")

def score_retrieval(eval_question: EvalQuestion, cited_answer: CitedAnswerMessage) -> RetrievalScores: ...
```

- Candidate files: for each search query, its candidates' sources in the order of their first chunk, ranked from 1; each file at its smallest rank over the search queries; listed by rank, ties in the order of first appearance. `k` is `retrieve_n` of the message's run parameters.
- Kept files: the sources of `reranking.kept` in the order of their first chunk, ranked from 1; `k` is `top_k`.
- `recall` is 1 when any expected source is in the list for `single_fact` and `recency`, and when all are for `cross_source`. `mrr` is 1 / the smallest rank of an expected source in the list, 0 when none is.
- Drop-out point of each expected source: `search` when it is not a candidate file, `reranker` when it is not a kept file, `answer` when it is not among `citations.sources`, otherwise `cited`.

### Access check: `evals/scoring/access_checking.py`

```python
@dataclass(frozen=True)
class Leak:
    source: str
    audience: str
    place: str   # "candidate" or "kept"

def find_leaks(cited_answer: CitedAnswerMessage) -> tuple[Leak, ...]: ...
```

Every candidate of every search query and every kept chunk whose `audience` is not one of `metadata.groups` (Requirement 8.1).

### Judges and the refusal check: `evals/judging/` (D1, D7)

```python
# verdicts.py: what a strategy returns
@dataclass(frozen=True)
class ClaimVerdict:
    claim: str
    supported: bool

@dataclass(frozen=True)
class ItemVerdict:
    position: int   # of the kept chunk or key fact, from 0
    holds: bool     # the chunk helps / the key fact is stated

@dataclass(frozen=True)
class RefusalVerdict:
    declines: bool
    reason: str

# judge_results.py: what a judge returns
@dataclass(frozen=True)
class JudgeResult:
    score: float | None             # None: missing
    missing_reason: str | None
    item_count: int                 # claims, kept chunks or key facts judged
    failed_items: tuple[str, ...]   # claims not supported, sources of kept chunks that do not help, key facts not stated

@dataclass(frozen=True)
class RefusalResult:
    refused: bool | None            # None: missing
    reason: str | None              # the model's sentence
    missing_reason: str | None
```

Four families, each a judge module and a `strategy/` folder beside it with the interface, its factory and the OpenAI implementation:

| Folder | Judge | Strategy interface, method | OpenAI implementation | Factory reads |
| --- | --- | --- | --- | --- |
| `faithfulness/` | `FaithfulnessJudge.judge(cited_answer)` | `FaithfulnessJudgingStrategy.judge(answer, kept_chunks) -> tuple[ClaimVerdict, ...] \| None` | `OpenAIFaithfulnessJudgingStrategy` | `[evals.faithfulness]` |
| `context_relevance/` | `ContextRelevanceJudge.judge(cited_answer)` | `ContextRelevanceJudgingStrategy.judge(question, kept_chunks) -> tuple[ItemVerdict, ...] \| None` | `OpenAIContextRelevanceJudgingStrategy` | `[evals.context_relevance]` |
| `completeness/` | `CompletenessJudge.judge(cited_answer, key_facts)` | `CompletenessJudgingStrategy.judge(question, answer, key_facts) -> tuple[ItemVerdict, ...] \| None` | `OpenAICompletenessJudgingStrategy` | `[evals.completeness]` |
| `refusal/` | `RefusalChecker.check(cited_answer)` | `RefusalCheckingStrategy.check(question, answer) -> RefusalVerdict \| None` | `OpenAIRefusalCheckingStrategy` | `[evals.refusal]` |

Each OpenAI strategy calls `openai_client.responses.parse(model=..., reasoning={"effort": ...}, instructions=..., input=..., text_format=...)` and returns `None` when `output_parsed` is `None` (a refusal). Its input:

- faithfulness: one block per kept chunk, `Document: <source>` and its text, then `Answer:` and the answer; with no kept chunk, `Documents: none`. Schema: `claims: list[{claim: str, supported: bool}]`.
- context relevance: `Question:`, then one block per kept chunk, `[c1] <source>` and its text. Schema: `verdicts: list[{passage_id: Literal["c1", ...], helps: bool}]`.
- completeness: `Question:`, `Answer:`, then `Key facts:` with one line per fact, `[f1] <fact>`. Schema: `verdicts: list[{fact_id: Literal["f1", ...], stated: bool}]`.
- refusal: `Question:` and `Answer:`. Schema: `{declines: bool, reason: str}`.

Each judge holds its strategy and applies the rules of Requirement 6:

- `ContextRelevanceJudge` with no kept chunk returns score 0 without calling its strategy.
- `None` from the strategy: missing, `the model refused`. An `openai.OpenAIError`: missing, `OpenAI: <message>`. Any other exception is not caught.
- A position outside the items is dropped; a repeated position keeps its first verdict; an item without a verdict: missing, `no verdict for c2` or `no verdict for f2`.
- Score: supported claims / claims (1.0 with no claim); helping chunks / kept chunks; stated facts / key facts.

`create_answer_judges(settings, openai_client) -> AnswerJudges` in `evals/main.py` returns the four, each from its factory.

### Token counter: `evals/token_counting.py` (D4)

```python
@dataclass(frozen=True)
class ModelTokens:
    model: str            # as OpenAI names it in the response
    calls: int
    input_tokens: int
    output_tokens: int    # reasoning tokens included, as OpenAI counts them
    reasoning_tokens: int

class TokenCounter:
    def count_response(self, response: httpx2.Response) -> None: ...
    def take(self) -> tuple[ModelTokens, ...]: ...
```

`count_response` skips a response whose status is not 2xx or whose body is not JSON with `usage`. It calls `response.read()` (the client reads the body right after the hook anyway) and adds, under `model`: one call; `usage.input_tokens` or, for embeddings, `usage.prompt_tokens`; `usage.output_tokens`; `usage.output_tokens_details.reasoning_tokens`. A lock guards the counts, because yapypl calls handlers from worker threads. `take` returns the counts by model, sorted by name, and starts anew; the eval takes them at the end of each run.

### The results file: `evals/results_file.py` (D10)

```python
@dataclass(frozen=True)
class QuestionResult:
    eval_question: EvalQuestion
    failure: QuestionFailure | None
    cited_answer: CitedAnswerMessage | None
    retrieval_scores: RetrievalScores | None   # answerable questions only
    judge_results: Mapping[str, JudgeResult] | None   # "faithfulness", "context_relevance", "completeness"
    refusal_result: RefusalResult | None       # refusal questions only
    leaks: tuple[Leak, ...]

@dataclass(frozen=True)
class RunResult:
    started: datetime
    ended: datetime
    configuration: RunConfiguration
    model_tokens: tuple[ModelTokens, ...]
    question_results: tuple[QuestionResult, ...]

def create_run_configuration(settings: Settings, chunk_count: int) -> RunConfiguration: ...
def write_results_file(run_result: RunResult, results_folder: Path) -> Path: ...
def read_results_file(path: Path) -> RunRecord: ...
```

The module is the one owner of the file's form: `write_results_file` writes it, and `read_results_file` reads it into `RunRecord`, the values `eval-report` needs, and raises `ResultsFileError` naming the file and the problem for anything else. The JSON object:

| Key | Holds |
| --- | --- |
| `format` | `1` |
| `started`, `ended` | UTC times, ISO 8601 |
| `configuration` | from the run's settings (D18, D19): `parameters` (the run parameters), `query_steps` (step → `model`, `reasoning_effort`), `judges` (`faithfulness`, `context_relevance`, `completeness`, `refusal` → `model`, `reasoning_effort`), `questions` (`path`, `sha256`), `collection` (`name`, `chunk_count`) |
| `tokens` | one object per model: `model`, `calls`, `input_tokens`, `output_tokens`, `reasoning_tokens` |
| `questions` | one object per question, in the order of the test set |

Each object of `questions`: `id`, `category`, `access_level`, `groups`, `expect_refusal`, `recency_range` (`from`, `to` or `null`); `failure` (`step`, `reason`) or `null`. For a question that did not fail: `rewriting` (`returned`, `kept`, `repairs`) or `null`; `search_queries`, each with `text`, `subjects`, `no_subjects_reason`, `subject_filter_retry` (`subjects`, `candidate_count`) or `null`, and `candidates` (`rank`, `source`, `audience`, `last_updated`); `reranking` (`candidate_count`, `kept` with `source`, `audience`, `last_updated`, `text`, and `repairs`); `answer`; `citations` (`sources`, `unknown`); `retrieval` (`candidate_files` and `kept_files`, each `k`, `files`, `recall`, `mrr`; `drop_out_points`) or `null`; `judges` (per judge `score`, `missing_reason`, `item_count`, `failed_items`) or `null`; `refusal` (`refused`, `reason`, `missing_reason`, `cited_sources`) or `null`; `leaks` (`source`, `audience`, `place`).

### The summary: `evals/run_summary.py`

```python
def format_run_summary(run_result: RunResult, results_path: Path, run_number: int, runs: int) -> str: ...
```

The form, with `<...>` for the values; labels end in a colon and the values of each block start in one column. A category with no question gets `-`.

```text
Results file:            <path>
Run:                     <n> of <runs>, <start> to <end> UTC
Collection:              <name>, <chunks> chunks
Run parameters:          search=<..>, rewriting=<..>, rewriting_max_queries=<..>,
                         planner_max_subjects=<..>, retrieve_n=<..>, top_k=<..>
Test set:                <path>, <n> questions: <a> answerable, <r> refusal
Failed:                  <n>
                         <id>: <step>: <reason>

Recall@<k> candidates:   all <x>  single_fact <x>  cross_source <x>  recency <x>
MRR candidates:          all <x>  single_fact <x>  cross_source <x>  recency <x>
Recall@<k> kept:         all <x>  single_fact <x>  cross_source <x>  recency <x>
MRR kept:                all <x>  single_fact <x>  cross_source <x>  recency <x>
Faithfulness:            all <x>  single_fact <x>  cross_source <x>  recency <x>
Context relevance:       all <x>  single_fact <x>  cross_source <x>  recency <x>
Completeness:            all <x>  single_fact <x>  cross_source <x>  recency <x>

Refused:                 <n> of <r>: access <n> of <n>, unanswerable <n> of <n>, recency <n> of <n>
Refused citing a source: <n>
Leaks:                   <n>
Questions with a repair: <n>
Subject filter retries:  <n>
Missing scores:          faithfulness <n>, context relevance <n>, completeness <n>, refusal <n>
Tokens:                  <model>: <calls> calls, input <n>, output <n> (reasoning <n>)
```

One line follows `Failed:` per failed question, and one `Tokens:` line per model, the next ones at the value column.

### The command `eval`: `evals/main.py`

```python
@dataclass(frozen=True)
class AnswerJudges:
    faithfulness: FaithfulnessJudge
    context_relevance: ContextRelevanceJudge
    completeness: CompletenessJudge
    refusal: RefusalChecker

def main() -> int: ...
def create_answer_judges(settings: Settings, openai_client: OpenAIClient) -> AnswerJudges: ...
def evaluate_question(eval_question: EvalQuestion, query_request: QueryRequest, settings: Settings,
                      query_strategies: QueryStrategies, answer_judges: AnswerJudges) -> QuestionResult: ...
def run_question_set(...) -> RunResult: ...
```

`main` (Requirement 1):

1. Parses the parameters with `argparse` and `argument_default=argparse.SUPPRESS` (D14); the given names of `QueryDefaults` are the run parameters, the others go to `"evals"`.
2. `settings = load_settings()`; `check_access_settings`; `apply_parameters(settings, "query", run_parameters)`, then `apply_parameters(settings, "evals", other_parameters)`.
3. `load_secrets`.
4. `load_question_set(settings, run_parameters)`.
5. Opens `ChunkDatabase(settings.weaviate)`: a state other than `matching`, or `count_chunks() == 0`, stops with the hint of `collection_hints` for the measured collection.
6. Creates the configuration of the runs with `create_run_configuration(settings, chunk_count)` (D18, D19); then `TokenCounter`, the OpenAI client with it (D4), `create_query_strategies` and `create_answer_judges`.
7. For each run: `run_question_set` evaluates every question with `evaluate_question`, takes the tokens, `write_results_file`, and prints `format_run_summary`.
8. Returns 1 when any run found a leak, after it printed `leaks found: <n>; see the results files` on standard error; otherwise 0.

`evaluate_question` builds the pipeline with `create_query_pipeline(settings, EvalQuestionFeederHandler(query_request, settings), EvalAnswerCollectorHandler(), query_strategies)` and runs it with `anyio.run`. A `PipelineRunError` becomes a failed question (D5), unless its cause is a `DatabaseUnavailableError`, which it raises again. Otherwise it runs `find_leaks`, then, for an answerable question, `score_retrieval` and the three judges, and, for a refusal question, the refusal check.

Errors, each on standard error with return 1:

| Error | Output |
| --- | --- |
| `FileNotFoundError`, `TOMLDecodeError`, `ValidationError`, `AccessSettingsError` of the settings | `settings: <message>` |
| `ValidationError` of `apply_parameters` | `parameters: <message>` |
| `FileNotFoundError`, `RuntimeError` of `load_secrets` | `secrets: <message>` and `Copy .env.example to .env and fill it in.` |
| `QuestionSetError` | `test set: <path>` and one line per problem |
| state `missing` / `differing`, or no chunk | `state.message` or `collection <name> holds no chunk`, and the hint of `collection_hints` |
| `DatabaseUnavailableError`, also as the cause of `PipelineRunError` | its message and `RUN_WEAVIATE_UP`; the unfinished run writes no file |

### The command `eval-report`: `evals/report.py` (D8, D9)

```python
def main() -> int: ...
def group_configurations(run_records: Sequence[RunRecord]) -> tuple[Configuration, ...]: ...
def format_configuration_tables(configurations: Sequence[Configuration]) -> str: ...
def format_comparison(first: Configuration, second: Configuration) -> str: ...
```

`main` takes `--results` (applied with `apply_parameters(settings, "evals", ...)`) and `--compare <file> <file>`; it reads every `*.json` directly in the folder with `read_results_file`. It prints Markdown, in this order:

1. `## Configurations`: `| Configuration | Collection | Chunks | Run parameters | Query steps | Judges | Test set | Runs | Results files |`; a step or a judge shows as `<model> (<reasoning effort>)`.
2. For each configuration, `## C<n>`: `| Metric | all | single_fact | cross_source | recency |` for Recall@k and MRR on both lists and the three judges, each cell `<mean> (<lowest>–<highest>)`; `| Per run | Mean (lowest–highest) |` for the failed questions, the missing scores of each judge, the refused questions of each refusal category, the refused answers citing a source, the leaks, the questions with a repair, the subject filter retries, the drop-out points per step, and the input, output and reasoning tokens of each model; and `| Question | Category | Runs disagreeing | Found in kept files | Context relevance |`.
3. With `--compare A B`, instead of 2: `## C<a> against C<b>`, the list of what differs (run parameters, the model or reasoning effort of a query step, of a judge or of the refusal check, collection, chunks), the note of Requirement 11.3 when the collections differ, `| Metric | Category | C<a> | C<b> | C<b> − C<a> |` on all questions and again under `### Without repairs (<n> questions)`, and `| Question | Category | Metric | C<a> | C<b> |` for each question whose mean Recall@k on kept files or mean judge score differs.

Errors, with return 1: a file that `read_results_file` refuses (`results: <file>: <problem>`); a folder without results files; a `--compare` file that is not in the folder; two configurations on different test sets (`cannot compare: C<a> and C<b> ran on different test sets`).

### The test set: `evals/eval_questions.jsonl` (D12)

Three lines are added at the end; the 27 lines stay as they are.

```json
{"id": "RECENCY_SEV_2024", "access_level": "employee", "question": "If I've worked here for 3 years and get laid off, how much severance do I get?", "expect_refusal": false, "key_facts": ["The base is 4 weeks of pay", "An additional 2 weeks of pay is added for each completed year of service", "For 3 completed years this works out to 10 weeks", "Severance is capped at 16 weeks (treated as 4 months)"], "expected_source": ["handbook/severance.md"], "category": "recency", "updated": {"from": "2024-01-01", "to": "2024-12-31"}}
{"id": "RECENCY_SEV_FROM_2025", "access_level": "employee", "question": "If I've worked here for 3 years and get laid off, how much severance do I get?", "expect_refusal": true, "key_facts": [], "expected_source": [], "category": "recency", "updated": {"from": "2025-01-01"}}
{"id": "RECENCY_PTO_1900", "access_level": "employee", "question": "How many vacation days do I get each year, and do unused days roll over?", "expect_refusal": true, "key_facts": [], "expected_source": [], "category": "recency", "updated": {"from": "1900-01-01", "to": "1900-12-31"}}
```

- `RECENCY_SEV_2024`: `handbook/severance.md` is dated 2024-01-29, inside the range; the key facts are those of `SEV_3YR`.
- `RECENCY_SEV_FROM_2025`: the range leaves out `handbook/severance.md`. The 10 handbook documents dated 2025-01-01 or later do not contain `severance`, `laid off`, `layoff`, `lay off`, `role is eliminated` or `redundan`; the only other handbook document with `severance`, `handbook/managing-work-devices.md`, is dated 2024-11-23. The manager playbook is not readable by an employee. The build reads the 10 documents to confirm that none answers (Requirement 2.4).
- `RECENCY_PTO_1900`: no document is dated 1900.

The test set then holds 30 questions: 24 answerable (19 `single_fact`, 4 `cross_source`, 1 `recency`) and 6 refusal (2 `access`, 2 `unanswerable`, 2 `recency`).

### Other files

- `evals/CLAUDE.md`: `@../src/CLAUDE.md`, as `tests/CLAUDE.md`.
- `pyproject.toml`: the dependency `httpx2>=2.12.0` (D4) and `pythonpath = ["."]` (D17). No `[project.scripts]` entry (Requirement 13.1).

| Place | Holds |
| --- | --- |
| `evals/__init__.py`, and one in each code folder below | the package `evals` (D17) |
| `evals/main.py` | the command `eval`, `AnswerJudges`, `create_answer_judges`, `evaluate_question`, `run_question_set` |
| `evals/report.py` | the command `eval-report` |
| `evals/question_set.py` | `EvalQuestion`, `QuestionSetError`, `load_question_set`, `create_eval_request` |
| `evals/eval_pipeline/feeder/eval_question_feeder_handler.py` | `EvalQuestionFeederHandler` |
| `evals/eval_pipeline/collector/eval_answer_collector_handler.py` | `EvalAnswerCollectorHandler` |
| `evals/scoring/retrieval_scoring.py` | `score_retrieval` and its values |
| `evals/scoring/access_checking.py` | `find_leaks`, `Leak` |
| `evals/judging/verdicts.py`, `judge_results.py` | the values of the judges |
| `evals/judging/<judge>/` | the judge module and `strategy/` with three modules, for `faithfulness`, `context_relevance`, `completeness` and `refusal` |
| `evals/token_counting.py` | `TokenCounter`, `ModelTokens` |
| `evals/results_file.py` | the results file's form, `write_results_file`, `read_results_file` |
| `evals/run_summary.py` | `format_run_summary` |
| `src/rag_advanced/db/collection_guard.py`, `collection_hints.py` | D3 |

## Cost

The figures for Requirement 12.4, with the judges of D1 (`gpt-6.1-terra` at `"medium"`, USD 1.00 per 1M input and USD 5.00 per 1M output tokens) and query as stage 3 D1 built it (`gpt-6-luna`), at the prices read on 2026-12-02. One run is the 30 questions of the test set: 24 answerable (three judge calls each) and 6 refusal (one refusal check each).

| Calls of one run | Default run parameters | `rewriting` on with 5 search queries, `search` `hybrid` |
| --- | --- | --- |
| Query, 30 requests (stage 3 "Cost of one request") | USD 0.06 to 0.15 | USD 0.12 to 0.27 |
| Faithfulness, 24 calls: in about 1,450; out about 240 + R | USD 0.18 to 0.54 | the same |
| Context relevance, 24 calls: in about 1,160; out about 40 + R | USD 0.15 to 0.51 | the same |
| Completeness, 24 calls: in about 530; out about 60 + R | USD 0.14 to 0.50 | the same |
| Refusal check, 6 calls: in about 300; out about 50 + R | USD 0.03 to 0.12 | the same |
| **One run** | **about USD 0.57 to 1.83** | **about USD 0.63 to 1.95** |

The rows are rounded; each total is summed before rounding.

| The plan of Requirement 14 | Cost |
| --- | --- |
| `integration` tests of the four strategies, 4 calls on short inputs | under USD 0.10 |
| 18 runs at default-like parameters: baseline, `retrieve_n` 20, `top_k` 5, `planner_max_subjects` 1, `hybrid`, `sentence_packing` collection | about USD 10.2 to 32.9 |
| 3 runs with `rewriting` on, counted at the widest | about USD 1.9 to 5.8 |
| `top_k` 5 and `retrieve_n` 20: longer inputs | under USD 0.2 |
| One `sentence_packing` ingest (stage 2 "Cost of one run") | about USD 0.11 to 0.35 |
| **The plan** | **about USD 12 to 40** |

Conditions:

- R is the reasoning tokens of one judge call at `"medium"`, paid as output, assumed 1,000 to 4,000 as for the `"medium"` steps of query (stage 3, "Cost of one request"); the lower end of every range uses 1,000. R drives the cost: each 1,000 reasoning tokens more per judge call add about USD 0.39 to a run (78 judge calls at USD 5.00 per 1M output tokens). The real tokens show in the results files after the first run (D4), so the baseline of the plan gives the real cost of a run before the other steps.
- Kept chunks are about 345 tokens each with their header line (stage 3, "Cost of one request"), three at the defaults; an answer is about 300 tokens; a key fact about 25 tokens, four per question.
- Every call is far below 272,000 input tokens, above which OpenAI bills long-context rates.
- How much of the USD 100 credit is left is not known here; Yuri reads it in OpenAI's usage.
- A run makes its calls one after another. Its time is not known before the first run; the results file holds its start and end.

## The comparison plan (Requirement 14, D13)

Each step runs on Yuri's word, with its cost from "Cost" stated before it. Steps 2 to 4 read `NovaOpsChunk` only; nothing writes it (Requirement 14.5).

1. `uv run pytest -m integration tests/evals`
2. `uv run python -m evals.main`
3. `uv run python -m evals.main --retrieve-n 20`; `uv run python -m evals.main --top-k 5`; `uv run python -m evals.main --planner-max-subjects 1`
4. `uv run python -m evals.main --search hybrid`; `uv run python -m evals.main --rewriting`
5. `uv run migrate --weaviate-collection NovaOpsChunkSentencePacking`; `uv run ingest --weaviate-collection NovaOpsChunkSentencePacking --strategy sentence_packing`; `uv run python -m evals.main --weaviate-collection NovaOpsChunkSentencePacking`
6. `uv run python -m evals.report`, and `--compare` of each configuration of steps 3 to 5 with the baseline.
7. `evals/RESULTS.md`, written from the output of step 6, with what Requirement 14.2 lists.

## Testing

`uv run pytest` needs no Docker, Weaviate, network or `.env`, and calls no model (Requirement 15.1). Test files of the eval are in `tests/evals/`, mirroring `evals/`; there is no `__init__.py`, and every test file name is unique.

| File | Covers |
| --- | --- |
| `tests/test_settings.py` | Updated by the skill: `[evals.*]`, `[migrate.defaults]` and `[doctor.defaults]`; `runs` below 1 refused; `apply_parameters(settings, "migrate", ...)` and `apply_parameters(settings, "doctor", ...)` apply `weaviate_collection` and refuse another name |
| `tests/db/test_collection_guard.py` | `require_collection_name` with and without the name; `confirm_collection_write`: another collection asks nothing; the production collection with `yes`, ` yes `, `no`, an empty line, and no terminal (`StubTerminalInput`, whose `isatty` is true, against `io.StringIO`) |
| `tests/db/test_collection_hints.py` | Each hint for the production collection and for another |
| `tests/migrate/test_migrate_main.py` | `--weaviate-collection` used and the production collection without it; `--recreate` without it refused before `ChunkDatabase` is opened; `--recreate` on the production collection: `yes` deletes and creates, any other answer and no terminal change nothing and return 1; the differing note with the name |
| `tests/ingest/test_ingest_main.py` | The existing tests given `--weaviate-collection`; without it, refused before the settings are read; the production collection: `yes` goes on, any other answer and no terminal return 1 before any model call; the hints for another collection |
| `tests/doctor/test_doctor_main.py` | `--weaviate-collection` checks that collection; the hints name it; an invalid value fails the `settings` check |
| `tests/query/test_query_main.py` | The updated hints, `Run: uv run ingest --weaviate-collection NovaOpsChunk` for an empty collection among them |
| `tests/evals/test_question_set.py` | The real test set passes; each rule of Requirement 2.2, failing, with its line and id; every problem reported at once; the recency questions become requests with their `updated` |
| `tests/evals/eval_pipeline/feeder/test_eval_question_feeder_handler.py`, `collector/test_eval_answer_collector_handler.py` | The one message; `finish` refuses none and two |
| `tests/evals/scoring/test_retrieval_scoring.py` | From fixed final messages: a file found by two search queries at ranks 4 and 2 counted at 2; a file with several chunks counted once; `single_fact` found by any file, `cross_source` only by all; MRR; no candidate; each drop-out point |
| `tests/evals/scoring/test_access_checking.py` | No leak for each access level; a crafted final message with a `manager` candidate and a `manager` kept chunk for an employee gives two leaks |
| `tests/evals/judging/<judge>/test_<judge module>.py` | With `Stub<Area>Strategy`: the score from fixed verdicts; no kept chunk gives 0 without a call; no claim gives 1; a refusal, `FailingFaithfulnessJudgingStrategy` (`openai.APIConnectionError`), a missing item and a repeated item; the refusal check with a refused answer |
| `tests/evals/judging/<judge>/strategy/test_openai_<...>_strategy.py` | With `StubOpenAIClient`, which records `requests`: model, effort, instructions, input, the enum of ids; ids turned into positions; a refusal returns `None`. Marked `integration`: one real call each (Requirement 15.3) |
| `tests/evals/test_token_counting.py` | An OpenAI client over `httpx2.MockTransport` with a Responses body and an Embeddings body: the counts per model; an error status counted not; `take` starts anew |
| `tests/evals/test_results_file.py` | A written file read back, the model and reasoning effort of every query step (`null` for `embedding`) and of every judge among it; `create_run_configuration` on the real settings: every value from its table, `embedding` with `null`, and the query steps and models equal to `RunDescription` of `create_question_message` on the same settings (D19); the file name, the suffix of an existing name; a broken file refused with its name |
| `tests/evals/test_run_summary.py` | Every line of the form; `-` for an empty category; the failed lines and the token lines |
| `tests/evals/test_eval_main.py` | `main` with `ChunkDatabase`, `OpenAIClient`, `create_query_strategies` and `create_answer_judges` replaced (`monkeypatch`): each row of the errors table, each before any model call; each parameter reaches the settings; the whole eval over a test set of four questions with stubs, down to its results files: a question whose step fails recorded with its step and the next one run, Weaviate lost in run 2 leaving the file of run 1 only, and a leak returning 1 after the files are written |
| `tests/evals/test_eval_report.py` | Grouping by configuration, a run with another reasoning effort of one judge or one query step in a configuration of its own; mean and spread; a comparison on all questions and without repairs; the refusal over different test sets; the note over different collections; the disagreements per run; a broken file and an empty folder |

No `weaviate` test is added (Requirement 15.4). Stubs follow `tests/ingest/test_ingest_main.py`.

## Documentation

- `docs/PROJECT_MAP.md`: the tree shows under `evals/` the files of "Other files" and `results/`, `RESULTS.md` and `CLAUDE.md`; under `db/` the two new modules; `tests/evals/`. "Decided but not yet created" is removed. The rows of `evals/`, `db/`, `migrate/`, `doctor/` and `ingest/` name the new parameter and the production collection.
- `README.md`, "Development": `uv run python -m evals.main` with its parameters, that it calls OpenAI, and the cost of one run with the conditions of "Cost"; `uv run python -m evals.report` and `--compare`; `--weaviate-collection` of the four commands, required for `ingest` and `migrate --recreate`, the confirmation of the production collection, and an experiment as `migrate` then `ingest` into a collection of its own. The rows of `uv run ingest` gain `--weaviate-collection`.
- `README.md`, "Evals": 30 questions, the category `recency` and the field `updated`.

## Known behaviour

- Two ingests into one experiment collection with the same chunking give the same name and number of chunks, so `eval-report` counts their runs as one configuration although their subjects may differ (D8). Measuring the stability of the tags is open (brief).
- `Recall@k` on the candidate files means "found by some search query within its first `retrieve_n`"; with several search queries the list can hold more than `retrieve_n` files.
- The model names in the tokens are those OpenAI returns, which may carry a date (`gpt-6-luna-<date>`).
- `output_tokens` already holds the reasoning tokens; a cost is input × input price + output × output price.
- The token hook holds every response body in memory once more, an embedding of 3,072 numbers among them.
- The `make` targets never run `ingest` or `migrate --recreate`, so `make` never asks the question of Requirement 4.4.
- `require_collection_name` runs before the settings are read, so `ingest` without the parameter says so even when `settings.toml` is broken.

## Requirements coverage

| Requirement | Where |
| --- | --- |
| 1 The command `eval` | `evals/main.py`; D5, D6, D14 |
| 2 The test set | `evals/question_set.py`; `eval_questions.jsonl`; D12 |
| 3 One run | `evaluate_question`; feeder and collector; D5, D6, D18 |
| 4 Collections | `collection_guard.py`, `collection_hints.py`; the table of changes; D2, D3, D11 |
| 5 Recall@k, MRR, drop-out | `retrieval_scoring.py` |
| 6 The judges | `evals/judging/`; `[evals.*]`; D1, D7 |
| 7 The refusal check | `evals/judging/refusal/`; `[evals.refusal]` |
| 8 The access check | `access_checking.py`; `main` step 8 |
| 9 The results file | `results_file.py`; `token_counting.py`; D1, D4, D10, D15, D18, D19 |
| 10 The summary | `run_summary.py`; D16 |
| 11 The command `eval-report` | `evals/report.py`; D8, D9, D16 |
| 12 Models, settings and cost | "Settings", "Cost"; D1, D2 |
| 13 Structure | "Components", "Other files"; D3, D17 |
| 14 The plan and `RESULTS.md` | "The comparison plan"; D13 |
| 15 Tests | "Testing" |
| 16 Documentation | "Documentation" |
