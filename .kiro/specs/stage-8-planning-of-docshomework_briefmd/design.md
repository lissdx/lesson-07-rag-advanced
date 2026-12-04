# Design: Stage 8, Subjects by vector at query

## Overview

This design carries out [`requirements.md`](requirements.md). It changes query in four ways:

- the query pipeline runs in its new order: rewriting when it is on, query embedding, subject planning, retrieval, then the steps of today (D5);
- the vector planner replaces the LLM planner: `SubjectPlanningProcessorHandler` searches the subject collection through `SubjectDatabase` with the query vector and keeps the sector, at most `planner_max_subjects` (D1, D6); the LLM planner's strategy, `[query.planning]`, `[subjects]` and their tests go (D13);
- `planner_sector` joins `[query.defaults]`, a run parameter of a request and of the eval (D11, D12);
- query and the eval check the subject collection before any model call (D8); the report, the final message and the results file show each planned subject with its similarity and name the planner by its method (D2, D3, D9, D10, D14).

Ingest, `migrate`, the doctor, retrieval and the steps after it keep their behaviour. The vector planner holds its own rule of the sector, and the vector tagging of stage 7 is not touched (D1).

```text
uv run query '<request>'
  │  settings, request, parameters (planner_sector among them), secrets: as today  ─▶ exit 1 at the first that fails
  ▼
  ChunkDatabase(settings.weaviate), SubjectDatabase(settings.weaviate)
                                                    ─▶ DatabaseUnavailableError: "Run: make weaviate-up", exit 1
    chunk_database.check_collection(), count_chunks()     as today ─▶ state + hint, exit 1
    check_subject_collection(subject_database, name)      missing / differing / empty ─▶ text + hint, exit 1
                                                    (no model call before this line)
    pipeline "query":
      QuestionFeederHandler                         QuestionMessage: the original question
      QueryRewritingProcessorHandler (rewriting on) QuestionMessage: the search queries kept
      QueryEmbeddingProcessorHandler                EmbeddedQuestionMessage: each search query with its vector
      SubjectPlanningProcessorHandler               PlannedQuestionMessage: + the planned subjects with similarities
                                                      query vector ─▶ subject_database.search_by_vector(vector, n)
                                                      _planned_subjects(found, planner_sector, max_subjects)
      RetrievalProcessorHandler                     RetrievedChunksMessage, as today
      Reranking, Answering, Citation, collector     as today
  print format_report(cited_answer), exit 0
```

The eval makes the same subject check after its check of the measured chunk collection, and builds the same pipeline per question.

## Sources read

- This repository: `docs/HOMEWORK_BRIEF.md` ("Already decided", "Structure", "Stages", item 8); the stage 3 requirements (Requirements 5, 11, 12) and design ("Cost of one request"); the stage 4 design ("Cost", D18, D19); the stage 7 requirements, design (D5 leaves the sharing of the rule to this stage) and tasks; `settings.toml` and `src/rag_advanced/settings.py`; every module of `src/rag_advanced/query/`; `src/rag_advanced/db/subject_database.py`, `collection_hints.py`, `weaviate_database.py` (`_search_errors`); `src/rag_advanced/ingest/main.py` and `processors/tagging/subject_tagging_processor_handler.py`; `evals/main.py`, `results_file.py`, `report.py`, `question_set.py`, `token_counting.py`; `tests/query/test_query_main.py`, `tests/evals/test_eval_main.py` and `tests/evals/conftest.py` (their stubs); `evals/EXPERIMENTS.md`, sections 5 to 8; `evals/experiments/scripts/vector_planning.py`; the results files `evals/experiments/results-healthy-index/2026-12-03T09-29-24Z.json` and `evals/results/2026-12-02T11-27-21Z.json` (their configurations and tokens).
- The local Weaviate, read over REST without a model call on 2026-12-04: `NovaOpsChunk` 388 objects, `NovaOpsSubject` 9, `NovaOpsChunkVectorSubjects` 388, `NovaOpsChunkCheck` 388.
- No web page, and no model call.

## Design decisions

D1 is Yuri's decision of the design review; D2 to D4 are his decisions of the requirements (`similarities`, `planner-name`, `acceptance`). D5 to D16 are the agent's calls, open to correction.

| Id | Decision | Reason |
| --- | --- | --- |
| D1 | Yuri's decision, option B. The vector planner keeps its own rule of the sector in its own module, `processors/planning/subject_planning_processor_handler.py`, as the private function `_planned_subjects(found_subjects, planner_sector, max_subjects)`; the vector tagging of stage 7, with its `_subjects_of`, is not touched. The option not taken, A, gave both steps one owner of the rule, a new module `src/rag_advanced/subject_sector.py`. | Yuri: the rule of query may change apart from the rule of ingest, such as a rule for the planner alone. So the two rules are two pieces of knowledge, each with its own reason to change (`src/CLAUDE.md`, rule 2: "Similar code is not necessarily shared knowledge"); today they agree on the sector, the edge included and ties by name (Requirement 2.4), and the tests of each hold that. The stage 7 code stays as built (rule 5). |
| D2 | Yuri's decision `similarities`, option A. The report gives each planned subject as `<subject> <similarity>`, two decimals, joined by `, `; the results file gives, beside `subjects`, the names as before, `similarities`, an object of each planned subject's name with its similarity. | Requirements 6.3 and 7.2. An object keyed by name keeps the pair together, which two parallel lists do not; `subjects` keeps its form, so the readers of the saved files, the scripts of `evals/experiments/` among them, read them as before. |
| D3 | Yuri's decision `planner-name`, option A. `vector_planner_name(settings)` returns `vector: <subject collection>, sector <planner_sector>`, such as `vector: NovaOpsSubject, sector 0.04`. `create_question_message` puts it in `RunDescription.models` as the model of `planning`; `create_run_configuration` puts it in `query_steps` as `StepModel(vector_planner_name(settings), None)`. | Requirements 6.2 and 7.1: one name, built from the run's settings (stage 4, D18), by one owner. The step keeps its key `planning`, so `eval-report` lists the change as a difference of the step; it moves after `embedding` in `query_steps` and in `RunDescription.models`, which follow the order of the steps (D14). |
| D4 | Yuri's decision `acceptance`: no refill; on his word, one eval run (`--runs 1`) on `NovaOpsChunk`, its planned subjects compared with the five runs of section 7, and the two query requests of the first acceptance point. | Requirement 11.4. Yuri refilled `NovaOpsSubject` and `NovaOpsChunk` on 2026-12-04. |
| D5 | The messages of query: `QuestionMessage` unchanged; `EmbeddedSearchQuery(text, vector)` and `EmbeddedQuestionMessage(metadata, rewriting, search_queries)`, made by the query embedding from a `QuestionMessage`; `PlannedSearchQuery(text, subjects, no_subjects_reason)`, its `subjects` now `tuple[FoundSubject, ...]`; new `PlannedEmbeddedSearchQuery(search_query, vector)`; `PlannedQuestionMessage(metadata, rewriting, search_queries)` of `PlannedEmbeddedSearchQuery`, made by the planner. `RetrievedSearchQuery.search_query` stays a `PlannedSearchQuery`; `SubjectFilterRetry.subjects` stays the names. | Requirement 1.1. Each message keeps its module and the role of the step that made it; the two swapped steps swap what they wrap. The vector rides with the planned search query to the retrieval, which needs it, and stops there: the final message holds no vector (`src/CLAUDE.md`, rule 7). The similarities ride on the planned subjects to the final message, which the report and the results file read. |
| D6 | `SubjectPlanningProcessorHandler(query_defaults_settings, subject_database, subject_count)` keeps its name and module, `processors/planning/subject_planning_processor_handler.py`, and has no strategy. It searches with `SubjectDatabase.search_by_vector(vector, subject_count)`, the operation of stage 7; `"all"` becomes `subject_count`. A search that returns no subject gives `no_subjects_reason = "the subject collection returned no subject"`. `vector_planner_name` lives in the same module. | The brief: "A handler that calls a model holds a strategy"; the vector planner calls none, as the vector tagging calls none. The constructor mirrors `SubjectTaggingProcessorHandler`. A failed search raises from `_search_errors()` as the search of chunks does, so query and the eval handle it as today (Requirement 2.8). |
| D7 | `QueryEmbeddingProcessorHandler` takes a `QuestionMessage` and passes an `EmbeddedQuestionMessage`; `RetrievalProcessorHandler` takes a `PlannedQuestionMessage`, gives the `ChunkFilter` the names of the planned subjects, and records the names in `SubjectFilterRetry`. | Requirements 1.2 to 1.4. The search of chunks filters by names, as the chunks hold them. |
| D8 | `query/main.py` gains `check_subject_collection(subject_database, production_collection_name) -> CheckedSubjectCollection`, which raises `SubjectCollectionError` with the text to print, and `CheckedSubjectCollection(subject_database, subject_count)`. `create_query_pipeline` takes the `CheckedSubjectCollection` after the strategies. Query and the eval open `SubjectDatabase(settings.weaviate)` beside `ChunkDatabase` and call the check after the chunk checks; the eval passes the value through `run_question_set` and `evaluate_question`. | Requirement 5: the two checks have one owner, with the text "query takes the subjects of each search query from it", which the eval prints too because it runs query's pipeline; the eval already takes `create_query_pipeline` and `create_query_strategies` from `query/main.py`. The value carries the count from the check to the planner, as `subject_count` goes to the vector tagging in stage 7, and keeps the eval's signatures from growing by two parameters each. It is a public contract change of `create_query_pipeline`, whose one other consumer is the eval. |
| D9 | `_subject_lines` of the report packs `<subject> <similarity>` items, breaking a line only between subjects, as `_candidate_lines` breaks only between candidates; the two share one private packer, `_packed_lines(prefix, items)`. With a search again, the last item ends with ` -> 0 candidates`. | Requirement 6.3. `textwrap` would break between a subject and its similarity; today the names hold no space, so a line breaks only between subjects, and D9 keeps that. |
| D10 | The results file: each search query keeps `subjects` (names) and `no_subjects_reason`, and gains `similarities` (D2). `RESULTS_FORMAT` stays 1; `_question_record` reads nothing new. | Requirement 7.2: a file saved before this stage, without `similarities`, reads as before. |
| D11 | `[query.defaults]` gains `planner_sector = 0.04` after `planner_max_subjects`; the skill gives `QueryDefaults` `planner_sector: NonNegativeFloat`, written by hand as `tagging_sector` is. | Requirement 3. In `[query.defaults]`, `apply_parameters` and `check_query_request` take it as a run parameter with no change. |
| D12 | `evals/main.py` adds `--planner-sector` (`type=float`); argparse refuses a value that is not a number with its usage message and exit code 2, as `--top-k abc` is refused; a negative number reaches the settings module, which refuses it with `parameters: <error>` and exit code 1. | Requirements 3.2 and 3.3: the pattern of the eval's other run parameters. |
| D13 | Removed: `processors/planning/strategy/` (`__init__.py`, `subject_planning_strategy.py`, `subject_planning_strategy_factory.py`, `openai_subject_planning_strategy.py`); `tests/query/query_pipeline/processors/planning/strategy/test_openai_subject_planning_strategy.py`; `QueryStrategies.subject_planning` and its factory call; `[query.planning]` and `[subjects]` with their comments, and by the skill the models `QueryPlanning` and `Subjects`, `Query.planning` and `Settings.subjects`, and their parts of `tests/test_settings.py`; `StubSubjectPlanningStrategy` of `tests/query/test_query_main.py` and `tests/evals/test_eval_main.py`. Two tests of ingest read `[subjects]` and change mechanically, with no change of the code of ingest: `test_create_subject_ingest_pipeline_run_inserts_every_subject_of_the_file_and_counts_them` of `tests/ingest/test_ingest_main.py` compares the subjects with the names of `data/subjects.json`, read by the test from `settings.ingest.defaults.subjects_source`, in place of `settings.subjects.names`; the comment of `tests/ingest/ingest_pipeline/feeder/test_subject_file_feeder_handler.py` that names `[subjects]` says instead that neither name is one of `data/subjects.json`, and its test `test_subject_file_feeder_handler_produce_returns_the_nine_subjects_of_the_real_file_in_order` is removed: it compared the real file with `[subjects]`, to keep two vocabularies from drifting apart, and with `[subjects]` gone there is one. | Requirement 4. `QueryStrategies` keeps the five strategies of the steps that call a model. The subject ingest test keeps its meaning: every subject of the file, in its order. |
| D14 | The final message's `RunDescription.models` and the configuration's `query_steps` keep five steps, in the new order of the pipeline: `rewriting`, `embedding`, `planning` (D3), `reranking`, `answering`. | Requirement 6.2. `RunDescription.models` is "in the order of the steps", and `query_steps` "in the order of `RunDescription.models`"; `tests/evals/test_results_file.py` checks that both name the same steps in the same order. `eval-report` groups by `json.dumps(..., sort_keys=True)`, so the order does not split a configuration. |
| D15 | Every test module mirrors its source: the planner's tests are rewritten with a `StubSubjectDatabase`; the tests that build a `PlannedSearchQuery` give it `FoundSubject` values. | "Names" of `CLAUDE.md`; Requirement 9. |
| D16 | Changed by Yuri at his approval of task 6.3. The acceptance's eval run writes its results file into `evals/experiments/results-healthy-index/`, given with `--results`, beside the runs it is compared with; the comparison with section 7 is a read-only script in the session's scratch, as the comparison of the stage 7 acceptance was. Then `uv run python -m evals.report --results evals/experiments/results-healthy-index`, with no model call, prints the rows of three configurations: this run on `NovaOpsChunk`; the five vector planner runs of section 7 on `NovaOpsChunkVectorSubjects`; and the three LLM planner runs on the rebuilt `NovaOpsChunk`, `2026-12-03T03-34-03Z`, `03-40-51Z` and `03-47-27Z`. The agent's first call, a folder in the session's scratch, was not taken. | Yuri: the results file stays in the repository beside the runs it is compared with. One run is not a configuration of the comparison plan, whose folder `evals/results/` holds three runs each, so it does not go there. |

## Settings

`[query.defaults]` gains `planner_sector` and a new comment for `planner_max_subjects` (D11, Requirement 3.1); `[query.planning]`, `[subjects]` and their comments go (D13); the comment at the top no longer names `[subjects]` among the shared tables, and the comment of `[query.defaults]` is unchanged:

```toml
# Tables are grouped by owner: [ingest...] belongs to ingest, [query...] to
# query, [evals...] to the eval, [migrate...] to migrate and [doctor...] to the
# doctor; [access], [embedding] and [weaviate] are shared.
```

```toml
[query.defaults]
search = "vector"              # vector, or hybrid: vector and BM25 fused by reciprocal rank (exercise 3)
rewriting = false              # rewrite the question into search queries before retrieval (exercise 4)
rewriting_max_queries = 5      # the most search queries the rewriting may keep; 1 or more
planner_max_subjects = "all"   # subjects the planner keeps at most: "all", or a number to narrow
planner_sector = 0.04          # subjects within this similarity of the best one; 0 or more
retrieve_n = 10                # candidates retrieved per search query; 1 or more
top_k = 3                      # chunks the reranker keeps for the answer; 1 or more
```

The `settings-from-toml` skill (Update) gives `QueryDefaults` one field and removes two models and their keys:

```python
class QueryDefaults(Table):
    search: Literal["vector", "hybrid"]
    rewriting: bool
    rewriting_max_queries: PositiveInt  # by hand: a count of 1 or more
    planner_max_subjects: Literal["all"] | PositiveInt
    planner_sector: NonNegativeFloat  # by hand: 0 or more
    retrieve_n: PositiveInt  # by hand: a count of 1 or more
    top_k: PositiveInt  # by hand: a count of 1 or more


class Query(Component):
    defaults: QueryDefaults
    rewriting: QueryRewriting
    reranking: QueryReranking
    answering: QueryAnswering
```

`QueryPlanning`, `Subjects` and the field `subjects` of `Settings` go. `WeaviateCollections.subjects`, the name of the subject collection, stays. No shared parameter is named `planner_sector`, so `_parameter_names_differ` passes. The skill updates `settings_data()` of `tests/test_settings.py`.

## Components

### The messages, `query/query_pipeline/shared/messages/` (D5)

```python
# embedded_question_message.py
@dataclass(frozen=True)
class EmbeddedSearchQuery:
    """A search query and the vector the embedding model computed from its text."""

    text: str
    vector: tuple[float, ...]


@dataclass(frozen=True)
class EmbeddedQuestionMessage(Message):
    """A request whose search queries each have their vector."""

    metadata: RequestMetadata
    rewriting: RewritingReport | None
    search_queries: tuple[EmbeddedSearchQuery, ...]


# planned_question_message.py
@dataclass(frozen=True)
class PlannedSearchQuery:
    """A search query and the subjects of its subject filter with their similarities, or why it has none."""

    text: str
    subjects: tuple[FoundSubject, ...]  # the planned subjects, the most similar first; empty: no subject filter
    no_subjects_reason: str | None  # None when subjects are given


@dataclass(frozen=True)
class PlannedEmbeddedSearchQuery:
    """A planned search query and its query vector, which the retrieval searches with."""

    search_query: PlannedSearchQuery
    vector: tuple[float, ...]


@dataclass(frozen=True)
class PlannedQuestionMessage(Message):
    """A request whose search queries each have their vector and their planned subjects."""

    metadata: RequestMetadata
    rewriting: RewritingReport | None
    search_queries: tuple[PlannedEmbeddedSearchQuery, ...]
```

`planned_question_message.py` no longer depends on `embedded_question_message.py`; the dependency now runs the other way only through the handlers.

### `processors/query_embedding/query_embedding_processor_handler.py` (D7)

`QueryEmbeddingProcessorHandler(ProcessorHandler[QuestionMessage, EmbeddedQuestionMessage])`: one `embed(text)` per search query, in their order, each giving `EmbeddedSearchQuery(text, vector)`. Its strategy and the strategy's tests are unchanged.

### `processors/planning/subject_planning_processor_handler.py` (D3, D6)

```python
NO_SUBJECT_REASON = "the subject collection returned no subject"


class SubjectPlanningProcessorHandler(ProcessorHandler[EmbeddedQuestionMessage, PlannedQuestionMessage]):
    """Plans each search query by its vector: the sector of planner_sector around the best subject of the subject
    collection, at most planner_max_subjects; with no subject found, no subject filter. Calls no model."""

    def __init__(
        self, query_defaults_settings: QueryDefaults, subject_database: SubjectDatabase, subject_count: int
    ) -> None: ...

    def handle(self, message: EmbeddedQuestionMessage) -> PlannedQuestionMessage: ...


def vector_planner_name(settings: Settings) -> str:
    """The name of the planner of a run: its method, its subject collection and its sector."""
    subject_collection_name = collection_name_of(settings.weaviate, CollectionKind.SUBJECTS)
    return f"vector: {subject_collection_name}, sector {settings.query.defaults.planner_sector}"


def _planned_subjects(
    found_subjects: Sequence[FoundSubject], planner_sector: float, max_subjects: int
) -> tuple[FoundSubject, ...]:
    """The sector around the best subject, cut to max_subjects; the most similar first, equal similarities in the
    order of their names; empty when no subject was found."""
    ranked = sorted(found_subjects, key=lambda subject: (-subject.similarity, subject.name))
    if not ranked:
        return ()
    edge = ranked[0].similarity - planner_sector
    return tuple(subject for subject in ranked if subject.similarity >= edge)[:max_subjects]
```

- `handle` plans each `EmbeddedSearchQuery` on its own: `search_by_vector(vector, subject_count)`, then `_planned_subjects(found, planner_sector, max_subjects)`, where `max_subjects` is `subject_count` for `"all"`; it returns `PlannedEmbeddedSearchQuery(PlannedSearchQuery(text, subjects, None or NO_SUBJECT_REASON), vector)`.
- `_planned_subjects` is the planner's own rule of the sector (D1). Today it agrees with `_subjects_of` of the vector tagging on the sector, the edge and the order (Requirement 2.4); it has a cut where the tagging has a minimum, and each may change apart from the other.
- `description` becomes "picks the subjects of each search query by its vector".
- The module docstring names the method of `evals/experiments/scripts/vector_planning.py` and section 7, and says that the planner reuses the vector of the query embedding.

### `processors/retrieval/retrieval_processor_handler.py` (D7)

`RetrievalProcessorHandler(ProcessorHandler[PlannedQuestionMessage, RetrievedChunksMessage])`. For each `PlannedEmbeddedSearchQuery`, `subject_names = tuple(subject.name for subject in search_query.subjects)` goes into `ChunkFilter(subjects=...)` and into `SubjectFilterRetry(subjects=...)`; the search with `planned.vector`, the search again and `RetrievedSearchQuery(search_query, candidates, subject_filter_retry)` are as today.

### `query_pipeline/shared/query_request.py` (D3, D14)

`create_question_message` builds `RunDescription.models` as `rewriting`, `embedding`, `planning` with `vector_planner_name(settings)`, `reranking`, `answering` (D14). Nothing else changes: `planner_sector` is a key of `QueryDefaults`, so `check_query_request` takes it as a run parameter.

### `src/rag_advanced/query/main.py` (D8, D9, D13)

```python
@dataclass(frozen=True)
class CheckedSubjectCollection:
    """The subject collection of a run, checked before any model call, and the number of subjects it holds."""

    subject_database: SubjectDatabase
    subject_count: int


class SubjectCollectionError(Exception):
    """The subject collection cannot be planned from; the message is what to print."""


def check_subject_collection(
    subject_database: SubjectDatabase, production_collection_name: str
) -> CheckedSubjectCollection:
    """Return the checked subject collection; raise SubjectCollectionError when it is missing, differs from the
    subject definition or holds no subject."""
```

- Missing: `f"{state.message}\n{missing_collection_hint(CollectionKind.SUBJECTS, name, production_collection_name)}"`, which gives `Run: uv run migrate subjects` for the production subject collection; differing: `f"{state.message}\n{differing_collection_note(CollectionKind.SUBJECTS, name)}"`; empty: `f"subject collection {name} holds no subjects; query takes the subjects of each search query from it\n{empty_collection_hint(CollectionKind.SUBJECTS, name)}"`.
- `main()` opens `ChunkDatabase(settings.weaviate) as chunk_database, SubjectDatabase(settings.weaviate) as subject_database` in one `with`, makes the chunk checks of today, then `check_subject_collection(subject_database, collection_name_of(settings.weaviate, CollectionKind.SUBJECTS))`; on `SubjectCollectionError` it prints the message to stderr and returns 1. The OpenAI client opens only after it.
- `QueryStrategies` holds five strategies; `create_query_strategies` no longer calls `SubjectPlanningStrategyFactory`.
- `create_query_pipeline(settings, question_feeder, cited_answer_collector, query_strategies, checked_subject_collection)` adds, after the rewriting, `QueryEmbeddingProcessorHandler`, then `SubjectPlanningProcessorHandler(query_defaults, checked.subject_database, checked.subject_count)`, then the processors of today.
- The report (D9): `_subject_lines` gives `", ".join` of `<name> <similarity:.2f>` items through `_packed_lines(prefix, items)`, the packer that `_candidate_lines` also uses; with a search again, ` -> 0 candidates` ends the last item and the next line is as today; with no subject, `none (<reason>)` as today.
- The module docstring: "It calls OpenAI: the rewriting when it is on, the embedding of each search query, the reranking and the answer."

### `evals/main.py` (D8, D12)

- `main()` opens `SubjectDatabase(settings.weaviate)` beside `ChunkDatabase`, and after `_collection_stop_text` calls `check_subject_collection(subject_database, collection_name_of(file_settings.weaviate, CollectionKind.SUBJECTS))`; on `SubjectCollectionError` it prints the message and returns 1, before `create_run_configuration` and the OpenAI client.
- `run_question_set` and `evaluate_question` take the `CheckedSubjectCollection` after `query_strategies` and pass it to `create_query_pipeline`.
- `_parse_arguments` adds `--planner-sector` (`type=float`, help "subjects within this similarity of the best one; 0 or more ([query.defaults])") after `--planner-max-subjects`.
- The module docstring keeps "the calls of query per question".

### `evals/results_file.py` (D3, D10)

- `create_run_configuration`: `query_steps` in the order of D14, with `("planning", StepModel(vector_planner_name(settings), None))` after `embedding`.
- `_found_data`: each search query gains `"similarities": {subject.name: subject.similarity for subject in retrieved.search_query.subjects}` after `"subjects"`, which becomes `[subject.name for subject in retrieved.search_query.subjects]`.
- `RESULTS_FORMAT`, `read_results_file` and `_question_record` are unchanged.

`evals/report.py` is unchanged: `_configuration_key` keeps the configurations of the two planners apart, and `_differences` prints `- planner_sector: None → 0.04` and `- planning: gpt-6-luna (low) → vector: NovaOpsSubject, sector 0.04` (Requirement 7.3).

## Cost

The figures of Requirement 8, for the models of `settings.toml`: `gpt-6-luna` at USD 0.10 per 1M input and USD 0.50 per 1M output tokens and `text-embedding-3-large` at USD 0.13 per 1M tokens (checked on 2026-12-01); `gpt-6.1-terra` at USD 1.00 and USD 5.00 (checked on 2026-12-02).

| One request | Default run: vector, no rewriting, `retrieve_n` 10, `top_k` 3 | Widest run: rewriting with 5 search queries, hybrid |
| --- | --- | --- |
| Rewriting (low) | none | in about 200; out about 100 + R(low) |
| Planning | none (was 1 call: in about 250, out about 20 + R(low)) | none (was 5 calls) |
| Query embedding | about 20 tokens | about 100 tokens |
| Reranking (medium) | in about 3,600; out about 30 + R(medium) | in about 17,500; out about 30 + R(medium) |
| Answering (medium) | in about 1,200; out about 250 + R(medium) | the same |
| **Cost of the request** | **about USD 0.0016 to 0.0046** (was 0.0018 to 0.0052) | **about USD 0.0032 to 0.0066** (was 0.0039 to 0.0093) |
| **One eval run, 30 questions** | **about USD 0.56 to 1.82** | **about USD 0.61 to 1.88** |

Conditions:

- R is the reasoning tokens of one call, paid as output: R(low) 200 to 1,000, R(medium) 1,000 to 4,000, as in stage 3; the judges and the refusal check as in stage 4, 1,000 to 4,000 per call, USD 0.51 to 1.68 of a run. The lower end of each range uses the lower R.
- Chunks of about 250 words at 1.3 tokens per word; the widest run assumes five search queries that share no candidate.
- The searches of the subject collection are queries to the local Weaviate and cost nothing.
- Measured, at the same prices: the vector planner's run `evals/experiments/results-healthy-index/2026-12-03T09-29-24Z.json` spent tokens worth about USD 0.13, the LLM planner's run `evals/results/2026-12-02T11-27-21Z.json` at the same run parameters about USD 0.14; their reasoning tokens were far below the assumed ranges. The run of this stage makes 30 embedding requests where that vector planner made 60, about USD 0.00006 less.
- The acceptance of D4: about USD 0.13 at the measured tokens, at most about USD 1.83 under the assumed ones.

## Testing

`uv run pytest` calls no model and needs no Weaviate (Requirement 9.1). The tests first, then the code, task by task.

| Test file | What it checks |
| --- | --- |
| `tests/test_settings.py` | By the skill: the real `settings.toml` with `planner_sector` 0.04 and without `[query.planning]` and `[subjects]`; by hand: a request parameter `planner_sector` set by `apply_parameters`, a negative one refused. |
| `tests/ingest/ingest_pipeline/processors/tagging/test_subject_tagging_processor_handler.py` | Unchanged, and passing (Requirement 9.4). |
| `tests/ingest/test_ingest_main.py`, `tests/ingest/ingest_pipeline/feeder/test_subject_file_feeder_handler.py` | The two places that read or name `[subjects]`, changed as D13 says; nothing else in `tests/ingest`. |
| `tests/query/query_pipeline/processors/planning/test_subject_planning_processor_handler.py` | Rewritten with a `StubSubjectDatabase` that records each `search_by_vector(vector, limit)`: the query vector of each search query and the subject count passed; no embedding call; the sector cut by a number; `"all"`; a sector of one; Δ = 0; the edge; equal similarities by name; several search queries each with its own vector; the same input twice; no subject found, with `NO_SUBJECT_REASON`; `vector_planner_name` of the settings. |
| `tests/query/query_pipeline/processors/query_embedding/test_query_embedding_processor_handler.py` | A `QuestionMessage` in; one strategy call per search query, in order; `EmbeddedSearchQuery(text, vector)` out. |
| `tests/query/query_pipeline/processors/retrieval/test_retrieval_processor_handler.py` | A `PlannedQuestionMessage` in; the vector and the subject names in each search; the search again with the names recorded. |
| reranking, answering, citation and collector tests | Their `PlannedSearchQuery` values hold `FoundSubject`s; nothing else changes. |
| `tests/query/query_pipeline/shared/test_query_request.py` | `RunDescription.models` with `planning` named by `vector_planner_name`; `planner_sector` accepted as a parameter. |
| `tests/query/test_query_main.py` | A `StubSubjectDatabase` patched in as `SubjectDatabase`; each failing subject check (missing, differing, empty), each with its text and no strategy call; `planner_sector: -1` refused with `parameters:`; the order of the steps through a shared log of the stub embedding strategy and the stub subject database, with rewriting on and off; the whole pipeline for an employee, down to the chunks the answering strategy is given; the report's `subjects:` line with similarities, packed only between subjects, with a search again and with none. |
| `tests/evals/conftest.py` | Its `PlannedSearchQuery` holds a `FoundSubject`. |
| `tests/evals/test_eval_main.py` | The `StubSubjectDatabase`; each failing subject check, without a strategy; `--planner-sector 0.06` reaching the settings, `--planner-sector abc` refused by argparse, `-1` with `parameters:`; the `CheckedSubjectCollection` reaching the pipeline. |
| `tests/evals/test_results_file.py` | `query_steps.planning` as `{"model": "vector: NovaOpsSubject, sector 0.04", "reasoning_effort": null}`; `planner_sector` in `parameters`; `subjects` and `similarities` of a search query; a file of the form before this stage, without `similarities`, read as before. |
| `tests/evals/test_eval_report.py` | One configuration of each planner kept apart; the comparison lists the two difference lines of Requirement 7.3. |

Removed with their modules (D13): `tests/query/query_pipeline/processors/planning/strategy/test_openai_subject_planning_strategy.py`, its `integration` test among them, and the `StubSubjectPlanningStrategy` stubs. `uv run pytest -m weaviate` is unchanged: `tests/db/test_subject_database_weaviate.py` keeps the test of `search_by_vector` of stage 7.

## Documentation

- `README.md` (Requirement 10.1): "The four exercises", item 1: the planner picks subjects by vector, in place of the LLM planner the assignment asks for, because it measured better (`evals/EXPERIMENTS.md`, section 7). "Development": `planner_sector` among the keys of `parameters`; query runs only when the subject collection matches its definition and holds subjects, which `migrate subjects` and `ingest subjects` prepare; a chunk collection whose subjects came from the LLM tagger mixes the two methods until its refill; `--planner-sector` among the parameters of the eval; the cost of one request and of one eval run, with the conditions of "Cost", where the planning calls are no longer counted.
- `docs/PROJECT_MAP.md` (Requirement 10.2): `processors/planning/` without `strategy/`; the `settings.toml` row with `planner_sector` and without the subjects of the shared tables; the `data/subjects.json` row: ingest and query both take subjects from the subject collection; the `db/` row: `SubjectDatabase` searches subjects by vector for the vector tagging and the vector planner; the `query/` row: `check_subject_collection` beside `create_query_strategies` and `create_query_pipeline`; the `query_pipeline/` row: the planner has no strategy, as the vector tagging has none.
- Docstrings (Requirement 10.3): `query/main.py` and the planner's module. `subject_tagging_processor_handler.py` is not touched (D1).

## Known behaviour

- Two embedding requests of the same text differ slightly (`evals/EXPERIMENTS.md`, section 2), so a subject at the edge of a sector can differ between two requests of the same search query.
- The eval on a chunk collection filled before stage 7, such as `NovaOpsChunkSentencePacking`, plans by vector against subjects of the LLM tagger: offline that mix cut 3 of 24 answerable questions (section 6). The results file names the collection and the planner, so such runs stay apart.
- Query and the eval read only the production subject collection of `[weaviate.collections]`; an experiment with another vocabulary needs that key changed for its run.
- The subject count is read once, by the check; a subject added while query runs is not searched until the next run.
- `naive_eval.py`, `vector_planning.py` and `try_vector_planning.py` of `evals/experiments/scripts/` import the removed strategy and no longer run; they are kept as history.
- Query and the eval open two Weaviate clients, one per database, as `ingest chunks` does since stage 7.

## Acceptance

1. `uv run pytest` and `uv run pytest -m weaviate` pass.
2. Without a model call: `uv run query` with `"parameters": {"planner_sector": -1}` prints `parameters:` and exits with 1; `uv run python -m evals.main --help` lists `--planner-sector`; `uv run python -m evals.main --planner-sector -1` prints `parameters:` and exits with 1.
3. On Yuri's word (D4): `uv run python -m evals.main --runs 1 --results evals/experiments/results-healthy-index` on `NovaOpsChunk` (D16); the read-only comparison of its planned subjects with the five section-7 files, each difference listed with its similarities; `uv run python -m evals.report --results evals/experiments/results-healthy-index` and the rows of the three configurations of D16; the two query requests of `L6_PROMO` and `PROMO_REPORT_MANAGER`.
4. The REST API counts 388 in `NovaOpsChunk`, 9 in `NovaOpsSubject`, 388 in `NovaOpsChunkVectorSubjects` and in `NovaOpsChunkCheck`; `make setup` ends with `ready`.

## Requirements coverage

| Requirement | Where |
| --- | --- |
| 1.1 to 1.6 | D5, D7, D8; `create_query_pipeline`; the messages |
| 2.1 to 2.3, 2.5, 2.6 | D6; the planner's module |
| 2.4 | D1; `_planned_subjects` |
| 2.7, 2.8 | D6 (`NO_SUBJECT_REASON`, `_search_errors()`) |
| 2.9 | D6: the planner returns subjects only; `ChunkFilter` keeps the groups and the recency range |
| 3.1 to 3.4 | D11, D12; "Settings" |
| 4.1 to 4.5 | D13, D14; the docstrings |
| 5.1 to 5.4 | D8; `check_subject_collection` |
| 6.1 to 6.5 | D2, D3, D5, D9 |
| 7.1 to 7.3 | D3, D10; `evals/report.py` unchanged |
| 8 | "Cost" |
| 9 | "Testing", D15 |
| 10 | "Documentation" |
| 11 | "Acceptance", D4, D16 |
| Non-functional 1 to 6 | D6, D8, "Cost", "Known behaviour" |
