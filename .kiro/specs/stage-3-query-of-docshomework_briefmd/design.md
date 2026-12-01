# Design: Stage 3, Query

## Overview

This design carries out [`requirements.md`](requirements.md). It adds:

- the command `query`, in `src/rag_advanced/query/main.py`, with `create_query_pipeline`, `create_query_strategies` and `format_report`;
- the yapypl handlers of query in `src/rag_advanced/query/query_pipeline/`, the messages they pass, and the check of a request in `query_pipeline/shared/query_request.py`;
- six strategy families with their factories: query rewriting, subject planning, query embedding, retrieval, reranking and answering;
- two search operations of `ChunkDatabase`, `search_by_vector` and `search_by_keywords`, with the values `ChunkFilter`, `RecencyRange` and `FoundChunk`;
- the new keys of `settings.toml`, `[access]`, `rewriting_max_queries` and the tables of the LLM steps, with the settings module and its tests;
- the command `query` in `pyproject.toml`, the tests, and the changes to `docs/PROJECT_MAP.md` and `README.md`.

```text
uv run query '<request>'
  │  load_settings   check_access_settings   check_query_request   apply_parameters("query")   load_secrets
  │  ChunkDatabase: check_collection() == matching, count_chunks() > 0
  ▼
Pipeline "query"
  QuestionFeederHandler             QuestionMessage: one search query, the original question
  QueryRewritingProcessorHandler    ─▶ QuestionMessage          QueryRewritingStrategy ── OpenAI, 1 call     only when rewriting is on
  SubjectPlanningProcessorHandler   ─▶ PlannedQuestionMessage   SubjectPlanningStrategy ── OpenAI, 1 call per search query
  QueryEmbeddingProcessorHandler    ─▶ EmbeddedQuestionMessage  QueryEmbeddingStrategy ── OpenAI Embeddings, 1 call per search query
  RetrievalProcessorHandler         ─▶ RetrievedChunksMessage   RetrievalStrategy ── ChunkDatabase: vector, or vector + BM25 fused
  RerankingProcessorHandler         ─▶ RerankedChunksMessage    RerankingStrategy ── OpenAI, 0 or 1 call
  AnsweringProcessorHandler         ─▶ AnswerMessage            AnsweringStrategy ── OpenAI, 1 call
  CitationProcessorHandler          ─▶ CitedAnswerMessage       code, no model
  CitedAnswerCollectorHandler          keeps the final messages
  │
  ▼
format_report: Question, Access level, Period; Answer; Sources; How it was found
```

One message per request goes through the pipeline and never splits. The command builds the pipeline for one request; the eval of stage 4 builds it with `create_query_pipeline` and its own feeder and collector, with the same processors (Requirement 14.3).

## Sources read

- The code of this repository: the settings module, `db/`, `ingest/` with its tests, `doctor/main.py` and `migrate/main.py`; yapypl 0.1.0 (`Pipeline`, the four handler classes, `Message`) and `weaviate-client` 4.25.1 (`near_vector`, `bm25`, `Filter`) in `.venv`.
- Lesson 06 query (`lesson-6-rag-work-labs/code/homework/src/chunking_study/query/`): the names of its modules only, listed with `find`. The read block of this session kept the contents closed. The names below follow those modules: `QuestionMessage`, `EmbeddedQuestionMessage`, `RetrievedChunksMessage`, `AnswerMessage`, `CitedAnswerMessage`, `QueryEmbeddingProcessorHandler` with `QueryEmbeddingStrategy`, `RetrievalProcessorHandler`, `AnsweringProcessorHandler` with `AnsweringStrategy`, `CitationProcessorHandler`.
- The course lab was not read, for the same reason; the planner and reranker below are written from the requirements.
- OpenAI, on 2026-12-01: [models](https://developers.openai.com/api/docs/models), [pricing](https://developers.openai.com/api/docs/pricing), [deprecations](https://developers.openai.com/api/docs/deprecations), and the model pages of [gpt-6-luna](https://developers.openai.com/api/docs/models/gpt-6-luna), [gpt-6.1-terra](https://developers.openai.com/api/docs/models/gpt-6.1-terra), [gpt-6.2-sol](https://developers.openai.com/api/docs/models/gpt-6.2-sol) and [gpt-6.2-astra](https://developers.openai.com/api/docs/models/gpt-6.2-astra). The deprecations page was read word for word up to about 40,000 of its 64,000 characters: every entry with a shutdown in 2026 or later. None of the four models is deprecated there; `gpt-6-luna`, `gpt-6.1-terra` and `gpt-6.2-sol` appear only as replacements. The unread rest holds the entries shut down before 2026.

## Design decisions

D1 to D3 are Yuri's answers, and D4 is the agent's call that Yuri kept as written. D5 to D18 are the agent's calls, open to correction.

| Id | Decision | Reason |
| --- | --- | --- |
| D1 | Yuri's choice, as recommended. Models of the LLM steps: `gpt-6-luna` for all four. Rewriting and planning at `reasoning_effort = "low"`; reranking and answering at `"medium"`. Price USD 0.10 per 1M input and USD 0.50 per 1M output tokens, reasoning tokens paid as output (pricing page, checked 2026-12-01). Query embedding stays `text-embedding-3-large` of `[embedding]`. | The four current text models are `gpt-6-luna` (USD 0.10 / 0.50), `gpt-6.1-terra` (USD 1 / 5), `gpt-6.2-sol` (USD 2 / 10) and `gpt-6.2-astra` (USD 8 / 40). Each has a 1,050,000-token context window and structured outputs, and none is deprecated. `gpt-6-luna` keeps one request at about USD 0.002 to 0.005 ("Cost of one request"), so the eval of stage 4 can run every lever many times on the USD 100 credit. A stronger model for reranking or answering is then one more lever to measure: a change of `model` in `settings.toml`. Alternatives: `gpt-6.1-terra` at `"low"` for answering, which OpenAI describes as "clear, natural writing" (about USD 0.005 to 0.011 per request); or `gpt-6.2-sol` at `"medium"` for reranking and answering (about USD 0.03 to 0.09 per request). |
| D2 | Yuri's choice, as recommended. Query embedding: query gets its own strategy family, `QueryEmbeddingStrategy`, `OpenAIQueryEmbeddingStrategy` and `QueryEmbeddingStrategyFactory`, in `processors/query_embedding/strategy/`. The layout follows Lesson 06. Its request is the same as ingest's: the model of `[embedding]`, `input=[text]`, no other parameter. | Stage 2 left it to stage 3. The query application then imports nothing from the ingest application. The cost is one duplicated call, `embeddings.create(model=..., input=[text])`, in two strategies. Both must send the same request, or the vectors stop being comparable: a change to one has to be made to the other. Alternatives: query imports `EmbeddingStrategy` of ingest (one call, but query depends on the internals of ingest); or the embedding strategy moves to a shared package used by both (one owner, but it moves code of stage 2). |
| D3 | Yuri's choice, as written. Names and places of the pipeline: the table of "Components", one module per class. Handlers: `QuestionFeederHandler`, `QueryRewritingProcessorHandler`, `SubjectPlanningProcessorHandler`, `QueryEmbeddingProcessorHandler`, `RetrievalProcessorHandler`, `RerankingProcessorHandler`, `AnsweringProcessorHandler`, `CitationProcessorHandler`, `CitedAnswerCollectorHandler`. Messages: `QuestionMessage`, `PlannedQuestionMessage`, `EmbeddedQuestionMessage`, `RetrievedChunksMessage`, `RerankedChunksMessage`, `AnswerMessage`, `CitedAnswerMessage`. Strategy folders: `rewriting/`, `planning/`, `query_embedding/`, `retrieval/`, `reranking/`, `answering/`. | The names of stage 2 D4 (`<what it does><Role>Handler`, `<Area>Strategy`, `<Kind><Area>Strategy`, `<Area>StrategyFactory`, `<What>Message`), the module names of Lesson 06, and the examples of `CLAUDE.md` (`RetrievalProcessorHandler`, `RerankingStrategyFactory`, `ListwiseRerankingStrategy`, `QuestionMessage`). |
| D4 | Kept as written by Yuri. The hybrid fusion runs in the project's code, in `HybridRetrievalStrategy`: reciprocal-rank fusion with the constant k = 60 over the vector list and the BM25 list, each of `retrieve_n`. The score of a chunk is the sum of 1 / (60 + rank) over the lists that hold it. Ties go to the better rank in the vector list, then in the BM25 list. The first `retrieve_n` are kept and ranked anew from 1. Weaviate's own `hybrid` query is not used, so `ChunkDatabase` has no hybrid operation (Requirement 13.1). | Requirement 8.3 asks for each search up to `retrieve_n` before the fusion. Weaviate's `hybrid` takes only the limit of the fused result, so the requirement would not hold. In code, the fusion is tested on two fixed lists without Weaviate. k = 60 is the constant of the original paper (Cormack, Clarke and Büttcher, 2009). It is a constant of the module, `_RRF_K`, not a setting, because no requirement makes it a lever. |
| D5 | `FoundChunk`, the chunk a search returns, lives in `db/collection_definition.py` beside `ChunkRecord`. A test checks that its fields, without `chunk_id` and `rank`, are the property names of the definition. `ChunkFilter` and `RecencyRange`, the inputs of a search, live in `db/chunk_database.py` beside the operations. | One owner of what the collection holds, as stage 2 D7 placed `ChunkRecord`. The filter values are the contract of the operations. |
| D6 | A search with no group returns an empty list without calling Weaviate. The access filter is `audience` `contains_any` of the groups; the subject filter is `subjects` `contains_any` of the subjects; the recency filter is `last_updated` `greater_or_equal` midnight UTC of `date_from` and `less_or_equal` midnight UTC of `date_to`. The filters are joined with `Filter.all_of`. | Requirement 13.2: no group finds nothing. Ingest writes `last_updated` as midnight UTC (`_property_value` of `chunk_database.py`), so a bound at midnight UTC includes the documents of that day (Requirement 6.3). The bounds are built by the same `_property_value`. |
| D7 | The check of a request lives in `query_pipeline/shared/query_request.py`: `check_access_settings`, `check_query_request` and `create_question_message`. The command and the eval of stage 4 call them. | Requirements 1.5 and 2.2: one check, written once, for every way into the pipeline. |
| D8 | One message type per step. A value that a message brings in lives in that message's module (`RewritingReport` in `question_message.py`, `PlannedSearchQuery` in `planned_question_message.py`, and so on); `RequestMetadata` and `RunDescription` live in `request_metadata.py`. The vectors are not carried past retrieval. | As the messages of ingest, each step's output is its own type, so a handler can only receive what the step before it produced. The final message carries what Requirement 11.1 lists and no vector (Requirement 14.2 needs the vector only up to retrieval). |
| D9 | `search` chooses a retrieval strategy: `VectorRetrievalStrategy` or `HybridRetrievalStrategy`, created by `RetrievalStrategyFactory` from `settings.query.defaults.search`. The filters and the search again without the subject filter (Requirement 8.5) are in `RetrievalProcessorHandler`, for either strategy. | A lever with two implementations is the case for a strategy. The rules of Requirements 2.3, 6.3 and 8.5 hold for every strategy, so they have one owner. |
| D10 | `ListwiseRerankingStrategy` gives the model short ids, `p1` to `pN` in retrieval order, each with the chunk's source and text. The enum of the schema is built per call from those ids. The strategy turns the ids the model returns back into chunk ids. | Weaviate's UUIDs cost about 20 tokens each, and a short id is harder to garble. The enum keeps the model to the candidates (Requirement 9.2). The handler still drops an id that is not a candidate, so the rule also holds for a stub. |
| D11 | `create_query_strategies(settings, openai_client, chunk_database)` in `query/main.py` returns a `QueryStrategies`, the six strategies of a run. `main` and the eval of stage 4 both call it. | One place that knows which factory creates which strategy; the eval needs the same six. |
| D12 | `format_report`, in `query/main.py` as `format_report` of ingest, builds the report with the standard library (`textwrap`). Long text is wrapped at 80 characters. The start of a chunk is its text with whitespace collapsed, cut at 70 characters, with `...` when cut. | Requirements 11.2 and 11.3. |
| D13 | `retrieve_n`, `top_k` and `rewriting_max_queries` are typed `PositiveInt` by hand after the `settings-from-toml` skill runs. The skill adds no constraints of its own, and it keeps hand-written ones on Update. | Requirements 3.4 and 4.3. |
| D14 | The date check of `updated` is query's own: `YYYY-MM-DD` by a regular expression, then `date.fromisoformat`. It repeats the rule of `_date_of`, the private helper of `CorpusFeederHandler`. | The frontmatter of a document and a query request are two contracts that can change apart. Sharing the helper would move code of stage 2 (`src/CLAUDE.md`, rule 1). |
| D15 | Citation reads every `[...]` of the answer, splits its content at `,` and `;`, and strips each name. | The answering instructions ask for `[<source>]`; a model may put two sources in one pair of brackets. |
| D16 | The OpenAI client keeps its defaults: 2 retries and a timeout of 10 minutes per request. A failed call, after them, stops the query (Requirement 1.10). | As stage 2 D15. |
| D17 | A request without `id` gets `uuid.uuid4().hex`. | Requirement 1.2; the eval gives the question's id. |
| D18 | `[access]` is a shared table with one key per access level. Its keys become the parameter names `access_employee` and `access_manager` of `apply_parameters`, which is why `check_query_request` lets `parameters` hold only the keys of `QueryDefaults` (Requirement 3.2). | The brief names it `[access]`. The eval reads the same table. |

## Settings

The `settings-from-toml` skill (Update) runs after these changes; then the constraints of D13 are written by hand (Requirement 12.5).

```toml
# --- Query -------------------------------------------------------------------
# Defaults of the run parameters of a query; `parameters` of a request may set
# any of them by its key: {"parameters": {"search": "hybrid", "top_k": 5}}.
[query.defaults]
search = "vector"              # vector, or hybrid: vector and BM25 fused by reciprocal rank (exercise 3)
rewriting = false              # rewrite the question into search queries before retrieval (exercise 4)
rewriting_max_queries = 5      # the most search queries the rewriting may keep; 1 or more
planner_max_subjects = "all"   # subjects the planner may pick: "all", or a number to narrow
retrieve_n = 10                # candidates retrieved per search query; 1 or more
top_k = 3                      # chunks the reranker keeps for the answer; 1 or more

# The rewriting: one call per request, when rewriting is on.
[query.rewriting]
model = "gpt-6-luna"         # USD 0.10 / 1M input, 0.50 / 1M output tokens (developers.openai.com, checked 2026-12-01)
reasoning_effort = "low"     # none, low, medium, high, xhigh or max; reasoning tokens are paid as output
instructions = """\
You turn a question about the company's documents into search queries for a document search. \
When the question asks one thing, return one search query: \
keep its key terms, names, levels and numbers, and leave out greetings and filler. \
When it asks several things, return one search query per thing. \
Return no more search queries than you are told. \
Do not answer the question."""

# The subject planner: one call per search query, which picks names of [subjects].
[query.planning]
model = "gpt-6-luna"         # USD 0.10 / 1M input, 0.50 / 1M output tokens (developers.openai.com, checked 2026-12-01)
reasoning_effort = "low"     # none, low, medium, high, xhigh or max; reasoning tokens are paid as output
instructions = """\
You pick the subjects under which a company would file the documents \
that answer a search query. \
Pick only names from the list you are given, each name once, \
and no more names than you are told. \
Pick none when no subject fits."""

# The listwise reranker: one call per request over the candidates of all search queries.
[query.reranking]
model = "gpt-6-luna"         # USD 0.10 / 1M input, 0.50 / 1M output tokens (developers.openai.com, checked 2026-12-01)
reasoning_effort = "medium"  # none, low, medium, high, xhigh or max; reasoning tokens are paid as output
instructions = """\
You rank passages of company documents by how well they answer a question. \
Return the ids of the passages that help answer it, the most useful first, \
and no more ids than you are told. \
Use only ids from the list you are given."""

# The answer: one call per request; the documents and the question follow the instructions.
[query.answering]
model = "gpt-6-luna"         # USD 0.10 / 1M input, 0.50 / 1M output tokens (developers.openai.com, checked 2026-12-01)
reasoning_effort = "medium"  # none, low, medium, high, xhigh or max; reasoning tokens are paid as output
instructions = """\
You answer questions about the company's documents. \
Answer only from the documents given to you; \
do not use any other knowledge. \
After each fact you state, put the name of the document it came from \
in square brackets, exactly as the name is written \
in the header line of that document. \
If the documents do not answer the question, \
say that the documents do not answer it."""

# --- Shared --------------------------------------------------------------------
# Who may read what: each access level with the groups whose documents it may
# read. A group is a value of a chunk's audience (all, manager). A new access
# level is one line here.
[access]
employee = ["all"]
manager = ["all", "manager"]
```

The `instructions` of `[query.answering]` keep their present text, shown above, which already asks for the citations of Requirement 10.2; only `model` and `reasoning_effort` are added. The comment at the top of the file, "Not here yet, added when chosen: the OpenAI models of the other LLM roles", becomes "the OpenAI models of the eval's judges".

The models the skill then holds (types by its rules; `reasoning_effort` as the `Literal` of `IngestTagging`, the closed set its comment lists):

```python
class QueryDefaults(Table):
    search: Literal["vector", "hybrid"]
    rewriting: bool
    rewriting_max_queries: PositiveInt   # D13, by hand
    planner_max_subjects: Literal["all"] | PositiveInt
    retrieve_n: PositiveInt              # D13, by hand
    top_k: PositiveInt                   # D13, by hand


class QueryRewriting(Table):     # likewise QueryPlanning, QueryReranking
    model: str
    reasoning_effort: Literal["none", "low", "medium", "high", "xhigh", "max"]
    instructions: str


class QueryAnswering(Table):     # gains model and reasoning_effort
    model: str
    reasoning_effort: Literal["none", "low", "medium", "high", "xhigh", "max"]
    instructions: str


class Query(Component):
    defaults: QueryDefaults
    rewriting: QueryRewriting
    planning: QueryPlanning
    reranking: QueryReranking
    answering: QueryAnswering


class Access(Table):
    employee: tuple[str, ...]
    manager: tuple[str, ...]


class Settings(Root):
    ...
    access: Access
```

`gpt-6.2-sol` and `gpt-6.2-astra` reject `reasoning_effort = "none"` (their model pages); the settings module does not know which model takes which effort, so such a pair fails at the first call with OpenAI's error.

## Components

### `src/rag_advanced/db/collection_definition.py` (addition)

```python
@dataclass(frozen=True)
class FoundChunk:
    """A chunk as a search found it: its id, its rank, and the properties of the definition."""

    chunk_id: str        # Weaviate's UUID of the object, as text
    rank: int            # 1 for the first chunk of a result
    text: str
    source: str
    corpus: str
    audience: Audience
    last_updated: date
    subjects: tuple[str, ...]
```

### `src/rag_advanced/db/chunk_database.py` (additions)

```python
@dataclass(frozen=True)
class RecencyRange:
    """Bounds on last_updated, both ends included; None leaves that end open."""

    date_from: date | None
    date_to: date | None


@dataclass(frozen=True)
class ChunkFilter:
    """What a search may find: the groups (required), the subjects and the recency range."""

    groups: tuple[Audience, ...]          # audience is one of them; empty finds nothing
    subjects: tuple[str, ...]             # empty: no subject filter
    recency_range: RecencyRange | None    # None: no recency filter


class ChunkDatabase:
    ...
    def search_by_vector(self, vector: Sequence[float], chunk_filter: ChunkFilter, limit: int) -> list[FoundChunk]: ...
    def search_by_keywords(self, text: str, chunk_filter: ChunkFilter, limit: int) -> list[FoundChunk]: ...
```

- Both return `[]` when `chunk_filter.groups` is empty, without a call (D6).
- `search_by_vector` calls `collection.query.near_vector(near_vector=list(vector), target_vector=_VECTOR_NAME, limit=limit, filters=where)`; `search_by_keywords` calls `collection.query.bm25(query=text, query_properties=["text"], limit=limit, filters=where)`. `where` is built by a private `_where(chunk_filter)` as D6 says.
- Each object becomes a `FoundChunk` with `chunk_id=str(obj.uuid)`, its rank in the result from 1, `last_updated` as `.date()` of the stored datetime, `audience` as `Audience`, `subjects` as a tuple.
- Both run inside a private context that turns `WeaviateConnectionError` into `DatabaseUnavailableError("REST", host, http_port, ...)` and `WeaviateGRPCUnavailableError` into `DatabaseUnavailableError("gRPC", host, grpc_port, ...)` (Requirement 13.5). They write nothing (Requirement 13.4).

### `query_pipeline/shared/query_request.py`

```python
class AccessSettingsError(Exception): ...   # "[access] manager: group 'managers' is not one of all, manager"
class RequestRefusedError(Exception): ...   # base of the two below; str(error) is the whole line
class AccessDeniedError(RequestRefusedError): ...    # "access denied: <reason>"
class InvalidRequestError(RequestRefusedError): ...  # "invalid request: <reason>"


@dataclass(frozen=True)
class QueryRequest:
    request_id: str
    question: str
    access_level: str
    groups: tuple[Audience, ...]
    recency_range: RecencyRange | None
    parameters: Mapping[str, Any]   # the run parameters as given


def check_access_settings(access_settings: Access) -> None: ...
def check_query_request(request: object, access_settings: Access) -> QueryRequest: ...
def create_question_message(query_request: QueryRequest, settings: Settings) -> QuestionMessage: ...
```

`check_access_settings` raises `AccessSettingsError` for the first group of `[access]`, in its order, that is not a value of `Audience` (Requirement 2.2).

`check_query_request` checks in this order and raises at the first problem:

| Problem | Error |
| --- | --- |
| not a `dict` | `access denied: the request is not a JSON object` |
| no `question` | `access denied: the request has no 'question'` |
| no `access_level` | `access denied: the request has no 'access_level'` |
| `access_level` not a key of `[access]` | `access denied: access level 'guest' is not one of employee, manager` |
| a field other than the five | `invalid request: field 'foo' is not allowed; the fields are question, access_level, id, updated, parameters` |
| `question` not a string, or empty after stripping | `invalid request: 'question' must be a text that is not empty` |
| `id` not a string, or empty | `invalid request: 'id' must be a text that is not empty` |
| `updated` not an object | `invalid request: 'updated' must be an object with from and to` |
| a key of `updated` other than `from`, `to` | `invalid request: updated key 'since' is not allowed; the keys are from, to` |
| `from` or `to` not a date `YYYY-MM-DD` (D14) | `invalid request: updated.from '2025-13-01' is not a date YYYY-MM-DD` |
| `parameters` not an object | `invalid request: 'parameters' must be an object of run parameters` |
| a parameter name not a key of `QueryDefaults` | `invalid request: 'access_employee' is not a run parameter; the run parameters are search, rewriting, rewriting_max_queries, planner_max_subjects, retrieve_n, top_k` |

The values of the parameters are not checked here; `apply_parameters` checks them (Requirement 3.3). `recency_range` is `None` without `updated` or with an empty `updated` (Requirement 6.3). The groups are `Audience` values of `[access]` for the access level. A missing `id` gets one (D17).

`create_question_message` returns `QuestionMessage(metadata=RequestMetadata(...), search_queries=(question,), rewriting=None)`, with `RunDescription(parameters=settings.query.defaults, models=(("rewriting", ...), ("planning", ...), ("embedding", settings.embedding.model), ("reranking", ...), ("answering", ...)))`.

### Messages: `query_pipeline/shared/messages/`

Each message is a frozen dataclass that subclasses yapypl's `Message`; each value is a frozen dataclass.

| Module | Class | Fields |
| --- | --- | --- |
| `request_metadata.py` | `RequestMetadata` | `request_id: str`, `question: str`, `access_level: str`, `groups: tuple[Audience, ...]`, `recency_range: RecencyRange \| None`, `run: RunDescription` |
| | `RunDescription` | `parameters: QueryDefaults`, `models: tuple[tuple[str, str], ...]` (step, model) |
| `question_message.py` | `QuestionMessage` | `metadata`, `search_queries: tuple[str, ...]`, `rewriting: RewritingReport \| None` |
| | `RewritingReport` | `returned: tuple[str, ...]` (as the model gave them), `kept: tuple[str, ...]`, `repairs: tuple[str, ...]` |
| `planned_question_message.py` | `PlannedQuestionMessage` | `metadata`, `rewriting`, `search_queries: tuple[PlannedSearchQuery, ...]` |
| | `PlannedSearchQuery` | `text: str`, `subjects: tuple[str, ...]` (empty: no subject filter), `no_subjects_reason: str \| None` |
| `embedded_question_message.py` | `EmbeddedQuestionMessage` | `metadata`, `rewriting`, `search_queries: tuple[EmbeddedSearchQuery, ...]` |
| | `EmbeddedSearchQuery` | `search_query: PlannedSearchQuery`, `vector: tuple[float, ...]` |
| `retrieved_chunks_message.py` | `RetrievedChunksMessage` | `metadata`, `rewriting`, `search_queries: tuple[RetrievedSearchQuery, ...]` |
| | `RetrievedSearchQuery` | `search_query: PlannedSearchQuery`, `candidates: tuple[FoundChunk, ...]`, `subject_filter_retry: SubjectFilterRetry \| None` |
| | `SubjectFilterRetry` | `subjects: tuple[str, ...]` (found no candidate), `candidate_count: int` (found without the subject filter) |
| `reranked_chunks_message.py` | `RerankedChunksMessage` | `metadata`, `rewriting`, `search_queries`, `reranking: RerankingReport` |
| | `RerankingReport` | `candidate_count: int`, `kept: tuple[FoundChunk, ...]`, `repairs: tuple[str, ...]` |
| `answer_message.py` | `AnswerMessage` | the fields of `RerankedChunksMessage` and `answer: str` |
| `cited_answer_message.py` | `CitedAnswerMessage` | the fields of `AnswerMessage` and `citations: Citations` |
| | `Citations` | `sources: tuple[str, ...]`, `unknown: tuple[str, ...]` |

`CitedAnswerMessage` is the final message: it carries every item of Requirement 11.1.

### Feeder: `feeder/question_feeder_handler.py`

```python
class QuestionFeederHandler(FeederHandler[QuestionMessage]):
    def __init__(self, question_messages: Sequence[QuestionMessage]) -> None: ...   # name "questions"
```

`produce` yields the given messages in their order. The command gives one; the eval of stage 4 has its own feeder.

### Rewriting: `processors/rewriting/`

```python
# strategy/query_rewriting_strategy.py
class QueryRewritingStrategy(ABC):
    @abstractmethod
    def rewrite(self, question: str, max_queries: int) -> tuple[str, ...]:
        """Return the search queries as the model gave them; () when it refused."""

# strategy/openai_query_rewriting_strategy.py
class OpenAIQueryRewritingStrategy(QueryRewritingStrategy):
    def __init__(self, query_rewriting_settings: QueryRewriting, openai_client: OpenAIClient) -> None: ...

# strategy/query_rewriting_strategy_factory.py
class QueryRewritingStrategyFactory:
    @staticmethod
    def create(settings: Settings, openai_client: OpenAIClient) -> QueryRewritingStrategy: ...

# query_rewriting_processor_handler.py
class QueryRewritingProcessorHandler(ProcessorHandler[QuestionMessage, QuestionMessage]):
    def __init__(self, query_defaults_settings: QueryDefaults, query_rewriting_strategy: QueryRewritingStrategy) -> None: ...
```

- The strategy calls `openai_client.responses.parse(model=..., reasoning={"effort": ...}, instructions=..., input=f"Return at most {max_queries} search queries.\n\nQuestion:\n{question}", text_format=SearchQueries)`, with `SearchQueries` a pydantic model with one field `search_queries: list[str]`.
- The handler strips each search query, drops the empty ones, keeps the first `rewriting_max_queries`, and keeps the original question when none is left (Requirement 4.4). Each repair is one line of `RewritingReport.repairs`: `rewriting: dropped 2 empty search queries`, `rewriting: kept the first 5 of 7 search queries`, `rewriting: the model returned no search query; kept the original question`.

### Subject planning: `processors/planning/`

```python
class SubjectPlanningStrategy(ABC):
    @abstractmethod
    def plan(self, search_query: str, max_subjects: int) -> tuple[str, ...]:
        """Return the subject names as the model gave them; () when it refused."""

class OpenAISubjectPlanningStrategy(SubjectPlanningStrategy):
    def __init__(self, query_planning_settings: QueryPlanning, subject_names: tuple[str, ...], openai_client: OpenAIClient) -> None: ...

class SubjectPlanningStrategyFactory:
    @staticmethod
    def create(settings: Settings, openai_client: OpenAIClient) -> SubjectPlanningStrategy: ...

class SubjectPlanningProcessorHandler(ProcessorHandler[QuestionMessage, PlannedQuestionMessage]):
    def __init__(self, query_defaults_settings: QueryDefaults, subjects_settings: Subjects, subject_planning_strategy: SubjectPlanningStrategy) -> None: ...
```

- The strategy works as `OpenAISubjectTaggingStrategy`: a schema with one field, `subjects: list[Literal[<the nine names>]]`, built once; the input is `Subjects:` with one name per line, `Pick at most <n>.`, and `Search query:` with the text.
- The handler asks for at most `len(names)` when `planner_max_subjects` is `"all"`, else that number. For each search query, the subject filter is dropped (`subjects=()`) with a reason when the answer is empty (`the planner picked no subject`) or breaks the rules of Requirement 5.3 (`the planner returned ('a', 'a'); expected different names of [subjects], at most 2`).

### Query embedding: `processors/query_embedding/` (D2)

```python
class QueryEmbeddingStrategy(ABC):
    @abstractmethod
    def embed(self, text: str) -> tuple[float, ...]: ...

class OpenAIQueryEmbeddingStrategy(QueryEmbeddingStrategy):
    def __init__(self, embedding_settings: Embedding, openai_client: OpenAIClient) -> None: ...

class QueryEmbeddingStrategyFactory:
    @staticmethod
    def create(settings: Settings, openai_client: OpenAIClient) -> QueryEmbeddingStrategy: ...

class QueryEmbeddingProcessorHandler(ProcessorHandler[PlannedQuestionMessage, EmbeddedQuestionMessage]):
    def __init__(self, query_embedding_strategy: QueryEmbeddingStrategy) -> None: ...
```

`embed` calls `openai_client.embeddings.create(model=embedding_settings.model, input=[text])` with no other parameter, the request of `OpenAIEmbeddingStrategy` of ingest (D2), and returns `tuple(response.data[0].embedding)`. The handler embeds each search query's text.

### Retrieval: `processors/retrieval/` (D4, D9)

```python
class RetrievalStrategy(ABC):
    @abstractmethod
    def retrieve(self, text: str, vector: Sequence[float], chunk_filter: ChunkFilter, limit: int) -> list[FoundChunk]: ...

class VectorRetrievalStrategy(RetrievalStrategy):
    def __init__(self, chunk_database: ChunkDatabase) -> None: ...   # search_by_vector

class HybridRetrievalStrategy(RetrievalStrategy):
    def __init__(self, chunk_database: ChunkDatabase) -> None: ...   # search_by_vector + search_by_keywords, fused (D4)

class RetrievalStrategyFactory:
    @staticmethod
    def create(settings: Settings, chunk_database: ChunkDatabase) -> RetrievalStrategy: ...

class RetrievalProcessorHandler(ProcessorHandler[EmbeddedQuestionMessage, RetrievedChunksMessage]):
    def __init__(self, query_defaults_settings: QueryDefaults, retrieval_strategy: RetrievalStrategy) -> None: ...
```

For each search query the handler retrieves with `ChunkFilter(groups=metadata.groups, subjects=search_query.subjects, recency_range=metadata.recency_range)` and `limit=retrieve_n`. When the search query has subjects and the result is empty, it retrieves again with `subjects=()` and records `SubjectFilterRetry(subjects, len(result))` (Requirement 8.5). The groups and the recency range are never left out.

### Reranking: `processors/reranking/` (D10)

```python
class RerankingStrategy(ABC):
    @abstractmethod
    def rerank(self, question: str, candidates: Sequence[FoundChunk], top_k: int) -> tuple[str, ...]:
        """Return the chunk ids the model named, in its order, repeats included; () when it refused."""

class ListwiseRerankingStrategy(RerankingStrategy):
    def __init__(self, query_reranking_settings: QueryReranking, openai_client: OpenAIClient) -> None: ...

class RerankingStrategyFactory:
    @staticmethod
    def create(settings: Settings, openai_client: OpenAIClient) -> RerankingStrategy: ...

class RerankingProcessorHandler(ProcessorHandler[RetrievedChunksMessage, RerankedChunksMessage]):
    def __init__(self, query_defaults_settings: QueryDefaults, reranking_strategy: RerankingStrategy) -> None: ...
```

- `ListwiseRerankingStrategy.rerank` gives the passages ids `p1` to `pN` and calls `responses.parse` with a schema built for the call, `passage_ids: list[Literal["p1", ..., "pN"]]`. The input is `Question:`, then one block per passage, `[p1] handbook/making-a-career.md` with its text on the next lines, and `Return the ids of at most <top_k> passages.` It returns the chunk ids of the ids the model gave.
- The handler lists the candidates of all search queries in retrieval order, each chunk once by `chunk_id` (Requirement 9.1). With none, it makes no call and keeps none (Requirement 9.4).
- It then drops ids that are not candidates, then repeats, and keeps the first `top_k` (Requirement 9.3). When nothing valid is left, it keeps the first `top_k` candidates in retrieval order (Requirement 9.5).
- Each repair is one line of `RerankingReport.repairs`: `reranking: dropped 1 repeated id`, `reranking: dropped 2 ids that are not candidates`, `reranking: kept the first 3 of 5 ids`, `reranking: the model named no candidate; kept the first 3 candidates in retrieval order`.

### Answering: `processors/answering/`

```python
class AnsweringStrategy(ABC):
    @abstractmethod
    def answer(self, question: str, kept_chunks: Sequence[FoundChunk]) -> str: ...

class OpenAIAnsweringStrategy(AnsweringStrategy):
    def __init__(self, query_answering_settings: QueryAnswering, openai_client: OpenAIClient) -> None: ...

class AnsweringStrategyFactory:
    @staticmethod
    def create(settings: Settings, openai_client: OpenAIClient) -> AnsweringStrategy: ...

class AnsweringProcessorHandler(ProcessorHandler[RerankedChunksMessage, AnswerMessage]):
    def __init__(self, answering_strategy: AnsweringStrategy) -> None: ...
```

`answer` calls `openai_client.responses.create(model=..., reasoning={"effort": ...}, instructions=..., input=...)` and returns `response.output_text`. The input is one block per kept chunk, in order, each `Document: <source>` on its own line followed by the chunk's text, the blocks separated by a blank line, then `Question: <question>`. With no kept chunk, the input is `Documents: none` and the question (Requirement 10.3).

### Citation: `processors/citation/citation_processor_handler.py`

```python
class CitationProcessorHandler(ProcessorHandler[AnswerMessage, CitedAnswerMessage]):
    def __init__(self) -> None: ...
```

It reads the names of every `[...]` of the answer (D15). Names that are the source of a kept chunk go to `sources`, every other name to `unknown`. Each name is listed once, in the order of its first citation (Requirement 10.4).

### Collector: `collector/cited_answer_collector_handler.py`

```python
class CitedAnswerCollectorHandler(CollectorHandler[CitedAnswerMessage, tuple[CitedAnswerMessage, ...]]):
    def __init__(self) -> None: ...   # name "cited-answers"
```

`handle` keeps the message; `finish` returns them in their order.

### `src/rag_advanced/query/main.py`

```python
@dataclass(frozen=True)
class QueryStrategies:
    query_rewriting: QueryRewritingStrategy
    subject_planning: SubjectPlanningStrategy
    query_embedding: QueryEmbeddingStrategy
    retrieval: RetrievalStrategy
    reranking: RerankingStrategy
    answering: AnsweringStrategy


def main() -> int: ...
def create_query_strategies(settings: Settings, openai_client: OpenAIClient, chunk_database: ChunkDatabase) -> QueryStrategies: ...
def create_query_pipeline[ResultT](
    settings: Settings,
    question_feeder: FeederHandler[QuestionMessage],
    cited_answer_collector: CollectorHandler[CitedAnswerMessage, ResultT],
    query_strategies: QueryStrategies,
) -> Pipeline[ResultT]: ...
def format_report(cited_answer: CitedAnswerMessage) -> str: ...
```

`create_query_pipeline` adds the feeder; `QueryRewritingProcessorHandler` only when `settings.query.defaults.rewriting` is on; then `SubjectPlanningProcessorHandler`, `QueryEmbeddingProcessorHandler`, `RetrievalProcessorHandler`, `RerankingProcessorHandler`, `AnsweringProcessorHandler`, `CitationProcessorHandler` and the collector (Requirements 4.1, 14.1). The handlers are named `questions`, `query-rewriting`, `subject-planning`, `query-embedding`, `retrieval`, `reranking`, `answering`, `citation` and `cited-answers`.

`main` (Requirement 1):

1. Parses one positional argument, `request`, with `argparse`.
2. `settings = load_settings()`; `check_access_settings(settings.access)`.
3. `json.loads(arguments.request)`; text that is not JSON counts as "not a JSON object". Then `query_request = check_query_request(request, settings.access)`.
4. `settings = apply_parameters(settings, "query", query_request.parameters)`.
5. `load_secrets(settings.base_dir)`.
6. Opens `ChunkDatabase(settings.weaviate)`; a state other than `matching`, or `count_chunks() == 0`, stops before any model call.
7. Opens `OpenAIClient()`, creates the strategies, the message (`create_question_message`) and the pipeline with `QuestionFeederHandler((message,))` and `CitedAnswerCollectorHandler()`, and runs it with `anyio.run(pipeline.run)`.
8. Prints `format_report(result[0])` and returns 0.

Errors, each on standard error with return 1:

| Error | Output |
| --- | --- |
| `FileNotFoundError`, `TOMLDecodeError`, `ValidationError` of `load_settings` | `settings: <message>` |
| `AccessSettingsError` | `settings: <message>` |
| `AccessDeniedError`, `InvalidRequestError` | the error's line |
| `ValidationError` of `apply_parameters` | `parameters: <message>` |
| `FileNotFoundError`, `RuntimeError` of `load_secrets` | `secrets: <message>` and `Copy .env.example to .env and fill it in.` |
| state `missing` / `differing` | `state.message` and `Run: make migrate` / `RECREATE_NOTE` of `migrate` |
| no chunk | `collection NovaOpsChunk holds no chunk` and `Run: uv run ingest` |
| `DatabaseUnavailableError`, also as the cause of `PipelineRunError` | its message and `RUN_WEAVIATE_UP` of `doctor` |
| `PipelineRunError` caused by `openai.OpenAIError` | `OpenAI: <message>` |
| any other `PipelineRunError` | `query: <the cause's message>` |

`format_report` (Requirement 11.3, D12) for the request of the example in the requirements:

```text
Question:      How do I get promoted?
Access level:  employee (groups: all)
Period:        from 2025-01-01 to 2026-06-30

Answer:
  For QA, the move from O3 to O4 asks for ... [handbook/titles-for-QA.md]. For
  programmers, the next level asks for ... [handbook/titles-for-programmers.md].

Sources:
  1. handbook/titles-for-QA.md            updated 2025-04-13
     "A QA engineer moves from O3 to O4 when ..."
  2. handbook/titles-for-programmers.md   updated 2025-04-28
     "A programmer moves to the next level when ..."
  Unknown citations: none

How it was found:
  Search query 1: How do I get promoted?
    subjects:    devices_security_and_systems -> 0 candidates
                 searched again without the subject filter -> 10 candidates
    candidates:  1 handbook/titles-for-QA.md,
                 2 handbook/titles-for-programmers.md,
                 3 handbook/titles-for-designers.md, ... (10)
  Reranker:      kept 3 of 10
                 1 handbook/titles-for-QA.md
                 2 handbook/titles-for-programmers.md
                 3 handbook/titles-for-designers.md
  Repairs:       none
```

The subject `devices_security_and_systems` is wrong for this question on purpose: it shows the search that finds nothing and the search again without the subject filter.

(The answer, the starts of the chunks and the ranks show the form only. The dates are the `last_updated` of those documents in `data/`, all inside the period; `handbook/making-a-career.md`, updated 2024-02-21, is outside it and so is not a candidate. `...` in `candidates` stands for the candidates the example leaves out, and the report lists them all.) `Period:` is `from <date>`, `to <date>`, `from <date> to <date>` or `none`. `subjects:` without a subject filter is `none (<reason>)`. A source column is padded to the longest cited source. A search query without candidates shows `candidates:  none (0)`. `Sources:` with no cited source of a kept chunk shows `none`. Under `Reranker:` follows one line per kept chunk, `<number> <source>` in the reranker's order, starting at the value column; with no kept chunk, no line follows. A kept chunk that the answer does not cite is listed there but not under `Sources:`, as `handbook/titles-for-designers.md` in the example. `Repairs:` lists the lines of `RewritingReport.repairs` and then those of `RerankingReport.repairs`, one per line, or `none`.

### `pyproject.toml`

`query = "rag_advanced.query.main:main"` in `[project.scripts]`. No new dependency.

## Cost of one request

These are the figures for Requirement 12.3, for the models of D1 (`gpt-6-luna` for every LLM step, USD 0.10 per 1M input and USD 0.50 per 1M output tokens; `text-embedding-3-large`, USD 0.13 per 1M tokens; prices of 2026-12-01).

| Call | Default run: vector, no rewriting, `retrieve_n` 10, `top_k` 3 | Widest run: rewriting with 5 search queries, hybrid |
| --- | --- | --- |
| Rewriting (low) | none | in about 200; out about 100 + R(low) |
| Planning (low) | 1 call: in about 250; out about 20 + R(low) | 5 calls: in about 1,250; out about 5 × (20 + R(low)) |
| Query embedding | about 20 tokens | about 100 tokens |
| Reranking (medium) | in about 3,600 (10 candidates); out about 30 + R(medium) | in about 17,500 (up to 50 candidates); out about 30 + R(medium) |
| Answering (medium) | in about 1,200 (3 chunks); out about 250 + R(medium) | the same |
| **Cost of the request** | **about USD 0.002 to 0.005** | **about USD 0.004 to 0.009** |

Conditions:

- A chunk is about 250 words, the `fixed_size` chunking of stage 2, at 1.3 tokens per word (an assumption, as in stage 2): about 325 tokens, plus about 20 for its id and source line.
- R is the reasoning tokens of one call, paid as output. They are not known before a real run. Assumed: R(low) 200 to 1,000 and R(medium) 1,000 to 4,000; the lower end of each range gives the lower cost. The real amounts show in OpenAI's usage after the acceptance.
- The widest run assumes that the five search queries share no candidate. Shared candidates lower the reranker's input.
- Every request is far below 272,000 input tokens, where `gpt-6-luna` is billed at long-context rates.
- The cost grows linearly with R: 1,000 more reasoning tokens per call add USD 0.0005 per call.
- With D1's alternatives, under the same conditions: `gpt-6.1-terra` at `"low"` for answering, about USD 0.005 to 0.011 for the default run; `gpt-6.2-sol` at `"medium"` for reranking and answering, about USD 0.03 to 0.09.
- The acceptance of Requirement 16 is four requests: under USD 0.03. One run of the `integration` tests is five calls on short inputs: under USD 0.01.
- One eval run of stage 4 over the 27 questions at the defaults would spend about USD 0.05 to 0.14 on query, before the judges.

## Testing

`uv run pytest` needs no Docker, Weaviate, network or `.env`, and calls no model (Requirement 15.1). The folders mirror `src/rag_advanced/`; there is no `__init__.py`, and every test file name is unique.

| File | Covers |
| --- | --- |
| `tests/test_settings.py` | Updated by the skill: `[query.*]`, `[access]`; `retrieve_n`, `top_k` and `rewriting_max_queries` below 1 refused |
| `tests/db/test_collection_definition.py` | Added: the fields of `FoundChunk` without `chunk_id` and `rank` are the property names of the definition |
| `tests/db/test_chunk_database.py` | Added: a search with no group returns `[]` without calling the client |
| `tests/db/test_chunk_database_weaviate.py` | Marked `weaviate`, on `TestNovaOpsChunk` with fixed vectors (Requirement 15.5): nearest first; groups `all` find no `manager` chunk, also the nearest; groups `all` and `manager` find both; no group finds none; subjects any-of; `from` alone, `to` alone and both, ends included; `from` later than `to` finds none; BM25 finds `O4` |
| `tests/query/query_pipeline/shared/test_query_request.py` | Every row of the table of `check_query_request`; a request without `id` gets one; `updated` absent and empty give no range; `check_access_settings` refuses a group outside `Audience`; `create_question_message` |
| `tests/query/query_pipeline/feeder/test_question_feeder_handler.py` | The messages in their order |
| `tests/query/query_pipeline/processors/rewriting/test_query_rewriting_processor_handler.py` | With `StubQueryRewritingStrategy`: one and several search queries kept; empty ones dropped; more than `rewriting_max_queries` cut; none and only empty ones keep the original question; each repair line |
| `tests/query/query_pipeline/processors/rewriting/strategy/test_openai_query_rewriting_strategy.py` | With `StubOpenAIClient`, which records `requests`: model, effort, instructions, input; a refusal returns `()`. Marked `integration`: one real call on the question of `REWRITE_SIDE_JOB_LAPTOP` |
| `tests/query/query_pipeline/processors/planning/test_subject_planning_processor_handler.py` | With `StubSubjectPlanningStrategy`: valid answers; none, a repeated name, a name outside the vocabulary and too many names each give `subjects=()` with their reason; `"all"` and a number |
| `tests/query/query_pipeline/processors/planning/strategy/test_openai_subject_planning_strategy.py` | The enum of the schema and the input. Marked `integration`: one real call on the question of `L6_PROMO` |
| `tests/query/query_pipeline/processors/query_embedding/test_query_embedding_processor_handler.py`, `strategy/test_openai_query_embedding_strategy.py` | The vector per search query; the request holds exactly `model` and `input=[text]` (D2). Marked `integration`: one real call returns 3072 floats |
| `tests/query/query_pipeline/processors/retrieval/test_retrieval_processor_handler.py` | With `StubRetrievalStrategy`, which records the filters it gets: the groups of each access level, the subjects and the recency range in every call; the search again without the subject filter keeps groups and range and records `SubjectFilterRetry`; no retry without subjects |
| `tests/query/query_pipeline/processors/retrieval/strategy/test_hybrid_retrieval_strategy.py` | The fusion of two fixed lists: order, ties, cut to the limit, ranks from 1; both searches get the same filter. `test_vector_retrieval_strategy.py`, `test_retrieval_strategy_factory.py`: one search; each `search` value creates its class |
| `tests/query/query_pipeline/processors/reranking/test_reranking_processor_handler.py` | With `StubRerankingStrategy`: a chunk found by two search queries listed once; `top_k` and fewer kept; an unknown id, a repeat and too many ids each repaired with their line; nothing valid falls back to retrieval order; no candidate makes no call |
| `tests/query/query_pipeline/processors/reranking/strategy/test_listwise_reranking_strategy.py` | The ids `p1` to `pN`, the enum, the input, ids turned back into chunk ids; a refusal returns `()`. Marked `integration`: one real call on five fixed passages |
| `tests/query/query_pipeline/processors/answering/test_answering_processor_handler.py`, `strategy/test_openai_answering_strategy.py` | The input: header lines, order, `Documents: none`. Marked `integration`: one real call on two fixed chunks |
| `tests/query/query_pipeline/processors/citation/test_citation_processor_handler.py` | Sources and unknown citations, two names in one pair of brackets, order of first citation, each once |
| `tests/query/query_pipeline/collector/test_cited_answer_collector_handler.py` | The messages in their order |
| `tests/query/test_query_main.py` | `main` with `ChunkDatabase`, `OpenAIClient` and `create_query_strategies` replaced (`monkeypatch`): each row of the errors table, each before any model call where Requirement 1 says so; a parameter reaches its handler; `rewriting` on adds the step. The whole pipeline with stubs for an employee, over a `StubChunkDatabase` that holds chunks of both groups and applies the groups it is given, down to the chunks `StubAnsweringStrategy` receives: none of the group `manager`. `format_report`: every form of `Period:`, the sources, the retry lines, the kept chunks under `Reranker:` and no line with none kept, the repairs, `none` forms, a "do not answer" answer with all sections |

Stubs follow `tests/ingest/test_ingest_main.py`: `StubChunkDatabase` records in `log`, `StubOpenAIClient` records `requests`, `FailingAnsweringStrategy` raises `openai.APIConnectionError`.

Requirement 16, the acceptance, is the real run on Yuri's word: the four requests, in order, each read from its report. The report shows no `audience`. For Requirement 16.2, every candidate of `L6_PROMO` has a source under `handbook/`, whose 15 documents all have the audience `all` (the ingest report of stage 2).

## Documentation

- `docs/PROJECT_MAP.md`: the tree shows under `query/` the file `main.py` and under `query_pipeline/` the folders `feeder/`, `processors/rewriting/`, `processors/planning/`, `processors/query_embedding/`, `processors/retrieval/`, `processors/reranking/`, `processors/answering/` (each with `strategy/`), `processors/citation/`, `collector/` and `shared/` (`query_request.py`, `messages/`), and `tests/query/`. "Decided but not yet created" keeps only the eval. The row of `query_pipeline/` says it has no splitter.
- `README.md`, "Development": `uv run query '{"question": "How do promotions work?", "access_level": "employee"}'`, the fields of a request, the run parameters, an example with `updated` and `parameters`, that it calls OpenAI, and the cost of one request with the conditions of "Cost of one request".

## Known behaviour

- The query opens `ChunkDatabase` in the main thread, and the retrieval calls it from a yapypl worker thread, as the collector of ingest does.
- A failed model call stops the whole run (Requirement 1.10). For the eval of stage 4 that means one failed call stops the run over all questions; Lesson 06 carried such a failure as a message of its own, which stage 4 may choose.
- The citation reads the text of a markdown link, `[text](url)`, as a citation; it lands among the unknown citations.
- When the client raises another error than the two of D6's context for a connection lost during a search, the query reports it as `query: <message>`.
- Pre-existing, outside this stage: the hints of a collection state have no single owner (stage 2, "Known behaviour"). The query adds the third literal `Run: make migrate`.
- `check_query_request` repeats the date rule of ingest's private `_date_of` (D14).

## Requirements coverage

| Requirement | Where |
| --- | --- |
| 1 The command and the request | `query/main.py`; `query_request.py`; D7, D17 |
| 2 The access filter | `[access]`; `check_access_settings`; `ChunkFilter`; `RetrievalProcessorHandler`; D6, D18 |
| 3 Run parameters | `[query.defaults]`; `check_query_request`; `apply_parameters`; D13, D18 |
| 4 Rewriting | `processors/rewriting/`; `[query.rewriting]` |
| 5 Subject planning | `processors/planning/`; `[query.planning]` |
| 6 Recency filter | `check_query_request`; `RecencyRange`; `RetrievalProcessorHandler`; D6, D14 |
| 7 Query embedding | `processors/query_embedding/`; D2 |
| 8 Retrieval | `processors/retrieval/`; D4, D9 |
| 9 Reranking | `processors/reranking/`; `[query.reranking]`; D10 |
| 10 Answering and citation | `processors/answering/`, `processors/citation/`; `[query.answering]`; D15 |
| 11 Final message and report | "Messages"; `format_report`; D8, D12 |
| 12 Models, settings and cost | "Settings", "Cost of one request"; D1, D16 |
| 13 db module operations | `chunk_database.py`, `collection_definition.py`; D5, D6 |
| 14 Pipeline structure | "Components"; `create_query_pipeline`; D3, D11 |
| 15 Tests | "Testing" |
| 16 Acceptance | "Testing", last paragraph |
| 17 Documentation | "Documentation" |
