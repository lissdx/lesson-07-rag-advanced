# Design: Stage 10, Planner minimum

## Overview

This design carries out [`requirements.md`](requirements.md). It changes query in three places:

- the vector planner fills its sector up to `planner_min_subjects`, in the order of similarity, before the cut to `planner_max_subjects`, in its own rule `_planned_subjects` (D3);
- `planner_min_subjects = 3` joins `[query.defaults]`, a run parameter of a request and of the eval (D6, D7);
- the settings module refuses a minimum above a numeric `planner_max_subjects`, for every source of the settings, before any connection to Weaviate and any model call (D4, D5).

The final message, the results file and `eval-report` take the new key with no change of their code: the description of the run holds `QueryDefaults`, and the configuration of a results file holds `query.defaults.model_dump()` (D1). Ingest, the vector tagging, retrieval and the steps after it keep their behaviour.

```text
uv run query '<request>'                    uv run python -m evals.main [--planner-min-subjects N ...]
  │ load_settings()                           │ load_settings()
  │   QueryDefaults validated:                │   QueryDefaults validated:
  │   min ≤ numeric max  ─▶ "settings: ...", exit 1
  │ check_query_request(...)                  │
  │ apply_parameters(settings, "query", p)    │ apply_parameters(file_settings, "query", run_parameters)
  │   QueryDefaults validated again           │   QueryDefaults validated again
  │   min ≤ numeric max  ─▶ "parameters: ...", exit 1
  ▼ secrets, Weaviate, the collection checks, the pipeline: as in stage 8
      SubjectPlanningProcessorHandler
        found = subject_database.search_by_vector(query vector, subject_count)
        _planned_subjects(found, planner_sector, planner_min_subjects, max_subjects)
          ranked ─▶ sector ─▶ filled up to planner_min_subjects ─▶ cut to max_subjects
```

## Sources read

- This repository: `docs/HOMEWORK_BRIEF.md` ("Already decided", the row of the levers; "Stages", items 7, 8 and 10); the stage 7 requirements (the glossary of the subjects of a document, Requirement 2.3); the stage 8 requirements and design (D1, D3, D6, D11, D12, D16); the stage 9 requirements (Requirements 4 and 7); the stage 4 design (D13, the lever values of the comparison plan); `settings.toml` and `src/rag_advanced/settings.py` (`QueryDefaults`, `apply_parameters`); `.agents/skills/settings-from-toml/SKILL.md` ("Update": hand-written validators and constraints are kept); `src/rag_advanced/query/query_pipeline/processors/planning/subject_planning_processor_handler.py`; `src/rag_advanced/ingest/ingest_pipeline/processors/tagging/subject_tagging_processor_handler.py` (`_subjects_of`); `src/rag_advanced/query/main.py` and `query_pipeline/shared/query_request.py`; `evals/main.py`, `results_file.py`, `report.py` (`_differences`, `_value`), `run_summary.py`, `question_set.py`, `token_counting.py`; the tests that build `QueryDefaults` or read `[query.defaults]`: `tests/test_settings.py`, `tests/query/test_query_main.py`, `tests/query/query_pipeline/shared/test_query_request.py`, the tests of the planner, the retrieval, the rewriting and the reranking, `tests/evals/conftest.py`, `tests/evals/test_eval_main.py`, `test_results_file.py`, `test_eval_report.py`, `test_run_summary.py`; `README.md` and `docs/PROJECT_MAP.md`; `evals/EXPERIMENTS.md`, sections 6 to 8.
- The results file of the stage 9 acceptance, `evals/experiments/results-healthy-index/2026-12-04T08-00-20Z.json`: its configuration, its tokens, the planned subjects of each search query and the record of `TOPIC_HOME_OFFICE`.
- Not read: issue #2, which `gh` could not open in this session (its configuration file lies outside the folders the session may read); its content is taken from the brief.
- No web page, no Weaviate request and no model call.

## Design decisions

D1 and D2 are Yuri's decisions of the requirements (`planner-name`, `acceptance`). D3 follows his decision D1 of the stage 8 design. D4 to D10 are the agent's calls, open to correction.

| Id | Decision | Reason |
| --- | --- | --- |
| D1 | Yuri's decision `planner-name`, option A. `vector_planner_name(settings)` stays `vector: <subject collection>, sector <planner_sector>`. `planner_min_subjects` reaches the description of the run through `RunDescription.parameters`, which is `settings.query.defaults`, and the configuration of a results file through `parameters=query.defaults.model_dump()` in `create_run_configuration`; neither needs a change of code. `eval-report` is unchanged: `_configuration_key` keeps a configuration without the key apart from one with it, and `_differences` prints `- planner_min_subjects: None → 3`, since `_value(None)` is `None`. The option not taken, B, added `, minimum <n>` to the name. | Requirements 4.1, 4.2 and 4.5. The minimum is a run parameter like `planner_max_subjects`, which the name does not carry either; the brief names the planner of a run by its method and Δ. |
| D2 | Yuri's decision `acceptance`, option A: on his word, one eval run (`--runs 1`) of the 41 questions on `NovaOpsChunk` at the defaults, into `evals/experiments/results-healthy-index/`, compared without a model call with the stage 9 run `2026-12-04T08-00-20Z.json` by a read-only script in the session's scratch and by `uv run python -m evals.report --compare`. The options not taken: B added one `uv run query` of the `TOPIC_HOME_OFFICE` question; C ran that query alone. | Requirement 8.4. The results file records the planned subjects with their similarities, the candidates and the answer of `TOPIC_HOME_OFFICE`, so the query of B would show only the printed form, which the ordinary tests cover. |
| D3 | The planner's own rule, `_planned_subjects(found_subjects, planner_sector, planner_min_subjects, max_subjects)`, private in `processors/planning/subject_planning_processor_handler.py`, gains the minimum: the ranked subjects; the sector; the sector when it holds at least `planner_min_subjects`, else the first `planner_min_subjects` ranked subjects; then the cut to `max_subjects`. The vector tagging's `_subjects_of` in `processors/tagging/subject_tagging_processor_handler.py` is not touched. | Yuri's decision D1 of the stage 8 design: the rule of query may change apart from the rule of ingest, so each side keeps its own. The brief asks for "the rule of the vector tagging with levers of its own" (Requirement 1.3): the two rules now agree on the sector and the filling, and differ in the cut, which only the planner has. `ranked[:planner_min_subjects]` gives every ranked subject when fewer were found, as `_subjects_of` does. |
| D4 | The refusal of a minimum above a numeric `planner_max_subjects` is a hand-written `model_validator(mode="after")` of `QueryDefaults` in `src/rag_advanced/settings.py`, `_planner_min_subjects_not_above_planner_max_subjects`. The planner trusts it and checks nothing itself. | Requirement 3.1: every source passes through the settings module. `load_settings` validates `settings.toml`; `apply_parameters` validates the settings as a whole after it sets the parameters of a request or of the eval's command line, so the check sees both keys whichever source set them. Query and the eval already turn a `ValidationError` of each into `settings: <error>` or `parameters: <error>` before the secrets, Weaviate and any model call. A check in the planner would come after the connection to Weaviate; a check in `check_query_request` would miss `settings.toml` and the eval's command line. The skill keeps hand-written validators on "Update" ("Validators and constraints that are rules of one product are the project's own and are written by hand"). |
| D5 | The error text is `planner_min_subjects (<minimum>) is above planner_max_subjects (<maximum>)`, raised as a `ValueError`, which pydantic reports for `query.defaults` as `Value error, <text>` inside its standard message. | Requirement 3.1: the error names both keys and both values. "Errors are pydantic's standard messages" (the skill). |
| D6 | `[query.defaults]` gains `planner_min_subjects = 3` after `planner_sector`, with the comment of Requirement 2.1. The skill ("Update") adds the field `planner_min_subjects: int` after `planner_sector` and the key to `settings_data()` of `tests/test_settings.py`; by hand the field becomes `PositiveInt  # by hand: a count of 1 or more`, as `tagging_min_subjects` is, and gets the validator of D4. | Requirement 2. The field order follows the file, so the list of run parameters in the refusal of an unknown parameter becomes `search, rewriting, rewriting_max_queries, planner_max_subjects, planner_sector, planner_min_subjects, retrieve_n, top_k`. No shared parameter is named `planner_min_subjects`, so `_parameter_names_differ` passes. |
| D7 | `evals/main.py` adds `--planner-min-subjects` (`type=int`) after `--planner-sector`. argparse refuses a value that is not a whole number (`1.5`, `abc`) with its usage message and exit code 2; 0 and a minimum above the maximum reach the settings module, which refuses them with `parameters: <error>` and exit code 1. `main()` needs no other change: `run_parameters` are the given names that are fields of `QueryDefaults`. | Requirements 2.2 and 2.3; the pattern of `--top-k` and `--planner-sector`. |
| D8 | The tests that run a command on the real `settings.toml`, or build a `QueryDefaults`, change where the minimum changes what they check, and only there: a test whose point is the minimum's effect expects the subjects the minimum gives; a test whose point is another lever, the sector or the breadth, sets `planner_min_subjects` 1 so that its lever alone decides; every direct `QueryDefaults(...)` gains the key. The places are listed under "Testing". | Requirement 6. A test that expected one planned subject at the defaults described the planner of stage 8; the new expectation is the behaviour this stage asks for, not a weaker assertion (`src/CLAUDE.md`, rule 5). |
| D9 | The tests of the planner keep a helper default of `planner_min_subjects=1`, under which every test of stage 8 keeps its expectations (Requirement 1.3); the new tests set the minimum they test. | Requirement 6.3: the tests of stage 8 that expect fewer planned subjects than the minimum run with a minimum of 1. |
| D10 | The comparison of D2 is a read-only script in the session's scratch, run by its path, with no model call: it reads the two results files and prints the checks of Requirement 8.4.2. When `handbook/benefits-and-perks.md` is not among the candidates of `TOPIC_HOME_OFFICE`, the subjects of its chunks are read from `NovaOpsChunk` over the REST API of the local Weaviate, with a filter on `source`. | Stage 8 D16 and stage 7: the comparisons of an acceptance are scratch scripts, not code of the project. |

## Settings

`[query.defaults]` gains one key (D6, Requirement 2.1); its other keys and the comment of the table are unchanged:

```toml
[query.defaults]
search = "vector"              # vector, or hybrid: vector and BM25 fused by reciprocal rank (exercise 3)
rewriting = false              # rewrite the question into search queries before retrieval (exercise 4)
rewriting_max_queries = 5      # the most search queries the rewriting may keep; 1 or more
planner_max_subjects = "all"   # subjects the planner keeps at most: "all", or a number to narrow
planner_sector = 0.04          # subjects within this similarity of the best one; 0 or more
planner_min_subjects = 3       # subjects the planner keeps at least; 1 or more, not above a numeric planner_max_subjects
retrieve_n = 10               # candidates retrieved per search query; 1 or more
top_k = 3                      # chunks the reranker keeps for the answer; 1 or more
```

The model after the skill and the hand-written part (D4 to D6):

```python
class QueryDefaults(Table):
    search: Literal["vector", "hybrid"]
    rewriting: bool
    rewriting_max_queries: PositiveInt  # by hand: a count of 1 or more
    planner_max_subjects: Literal["all"] | PositiveInt
    planner_sector: NonNegativeFloat  # by hand: 0 or more
    planner_min_subjects: PositiveInt  # by hand: a count of 1 or more
    retrieve_n: PositiveInt  # by hand: a count of 1 or more
    top_k: PositiveInt  # by hand: a count of 1 or more

    @model_validator(mode="after")
    def _planner_min_subjects_not_above_planner_max_subjects(self) -> Self:
        # by hand: the planner fills up to the minimum, then cuts to the maximum; a minimum above it contradicts it.
        if self.planner_max_subjects != "all" and self.planner_min_subjects > self.planner_max_subjects:
            raise ValueError(
                f"planner_min_subjects ({self.planner_min_subjects}) is above "
                f"planner_max_subjects ({self.planner_max_subjects})"
            )
        return self
```

`model_validator` and `Self` are imported by the module already, for the validators of its template part.

What each source prints (Requirements 2.2 and 3.1):

| Source | Example | Printed first | Exit |
| --- | --- | --- | --- |
| `settings.toml` | `planner_max_subjects = 2` with `planner_min_subjects = 3` | `settings: ` and pydantic's message | 1, query and the eval |
| `parameters` of a request | `{"planner_max_subjects": 1}` at the default minimum 3; `{"planner_min_subjects": 0}` | `parameters: ` and pydantic's message | 1 |
| the eval's command line | `--planner-max-subjects 1`; `--planner-min-subjects 0` | `parameters: ` and pydantic's message | 1 |
| the eval's command line | `--planner-min-subjects 1.5` | argparse's usage and error | 2 |

## Components

### `processors/planning/subject_planning_processor_handler.py` (D3)

```python
class SubjectPlanningProcessorHandler(ProcessorHandler[EmbeddedQuestionMessage, PlannedQuestionMessage]):
    """Plans each search query by its vector: the sector of planner_sector around the best subject of the subject
    collection, filled up to planner_min_subjects, at most planner_max_subjects; with no subject found, no subject
    filter. Calls no model."""

    def __init__(
        self, query_defaults_settings: QueryDefaults, subject_database: SubjectDatabase, subject_count: int
    ) -> None:
        super().__init__(name="subject-planning", description="picks the subjects of each search query by its vector")
        self._planner_sector = query_defaults_settings.planner_sector
        self._planner_min_subjects = query_defaults_settings.planner_min_subjects
        planner_max_subjects = query_defaults_settings.planner_max_subjects
        self._max_subjects = subject_count if planner_max_subjects == _ALL_SUBJECTS else planner_max_subjects
        self._subject_database = subject_database
        self._subject_count = subject_count

    def _planned(self, embedded: EmbeddedSearchQuery) -> PlannedEmbeddedSearchQuery:
        found_subjects = self._subject_database.search_by_vector(embedded.vector, self._subject_count)
        subjects = _planned_subjects(found_subjects, self._planner_sector, self._planner_min_subjects, self._max_subjects)
        ...  # as in stage 8


def _planned_subjects(
    found_subjects: Sequence[FoundSubject], planner_sector: float, planner_min_subjects: int, max_subjects: int
) -> tuple[FoundSubject, ...]:
    """The sector around the best subject, filled up to planner_min_subjects, cut to max_subjects; the most similar
    first, equal similarities in the order of their names; empty when no subject was found."""
    ranked = sorted(found_subjects, key=lambda subject: (-subject.similarity, subject.name))
    if not ranked:
        return ()
    edge = ranked[0].similarity - planner_sector
    sector = [subject for subject in ranked if subject.similarity >= edge]
    planned = sector if len(sector) >= planner_min_subjects else ranked[:planner_min_subjects]
    return tuple(planned[:max_subjects])
```

- `handle`, `vector_planner_name` and `NO_SUBJECT_REASON` are unchanged. With no subject found, `_planned_subjects` returns `()` before the filling, so the search query keeps `NO_SUBJECT_REASON` (Requirement 1.4).
- The filling takes the ranked subjects in their order, so subjects of equal similarity where it stops come in the order of their names (Requirement 1.2).
- With `"all"`, `max_subjects` is `subject_count`, so the cut takes nothing away; a minimum above `subject_count` keeps every ranked subject (Requirement 3.2). With a number, the settings guarantee `planner_min_subjects <= max_subjects`, so the cut never leaves fewer than the minimum.
- The module docstring: "and the search query takes the subjects within the sector `planner_sector` of the best one, filled up to at least `planner_min_subjects` in the order of similarity, at most `planner_max_subjects`", in place of "…at most `planner_max_subjects`, with no minimum"; the sentence on the planner's own rule (stage 8 design D1) stays, and gains that the rule now has a minimum of its own, as the tagging has.

### `src/rag_advanced/settings.py` (D4 to D6)

As "Settings" above. `apply_parameters`, `load_settings` and the template part are unchanged.

### `evals/main.py` (D7)

```python
    parser.add_argument(
        "--planner-min-subjects",
        type=int,
        help="subjects the planner keeps at least; 1 or more, not above a numeric --planner-max-subjects "
        "([query.defaults])",
    )
```

after `--planner-sector`. Nothing else in the module changes.

### Unchanged

`query/main.py`, `query_pipeline/shared/query_request.py`, the messages, `evals/results_file.py`, `evals/report.py`, `evals/run_summary.py` and `evals/question_set.py` take the new key through `QueryDefaults` (D1): `check_query_request` accepts every field of `QueryDefaults` as a run parameter, `RunDescription.parameters` is `QueryDefaults`, `create_run_configuration` dumps it, and the run summary prints every parameter of the configuration.

## Cost

No change (Requirement 5). The planner searches the local Weaviate once per search query, as in stage 8; the retrieval keeps `retrieve_n` candidates per search query, so the reranking prompt and the answering prompt are of the same size; the number of model calls and embedding requests stays. The figures of the README hold with their conditions: one request about USD 0.0016 to 0.0046 at the defaults and about USD 0.0032 to 0.0066 with the rewriting into five search queries and hybrid search; one eval run of the 41 questions about USD 0.79 to 2.58 and 0.86 to 2.66, at the prices of `settings.toml` (checked on 2026-12-01 and 2026-12-02), reasoning tokens paid as output, 200 to 1,000 per `"low"` call and 1,000 to 4,000 per `"medium"` and judge call (stage 9 design, "Cost").

The acceptance run of D2, measured at the tokens of the stage 9 run `2026-12-04T08-00-20Z.json`, the same run parameters apart from the minimum:

| Model | Calls | Input tokens | Output tokens (reasoning included) | Cost at the prices of `settings.toml` |
| --- | --- | --- | --- | --- |
| `gpt-6-luna` | 81 | 175,174 | 15,063 (9,476 reasoning) | about USD 0.025 |
| `gpt-6.1-terra` | 111 | 95,534 | 11,597 (3,244 reasoning) | about USD 0.154 |
| `text-embedding-3-large` | 41 | 630 | none | under USD 0.0001 |
| **Run** | | | | **about USD 0.18** |

If the run spends as many tokens as that one, it costs about USD 0.18; at most about USD 2.58 under the assumptions above. The comparison script and `eval-report` call no model.

## Testing

`uv run pytest` calls no model and needs no Weaviate (Requirement 6.1). The tests first, then the code, task by task.

| Test file | What it checks |
| --- | --- |
| `tests/test_settings.py` | By the skill: `settings_data()` with `planner_min_subjects` 3. By hand: the real `settings.toml` has `planner_min_subjects` 3; `apply_parameters` sets it and leaves the other query keys; `planner_min_subjects` joins the names of `test_apply_parameters_refuses_a_query_count_below_one` (0 refused); 1.5 refused; a minimum above a numeric `planner_max_subjects` refused by `build_settings`, and by `apply_parameters` with either key given as the parameter, each error naming both keys; a minimum equal to it accepted; a minimum of 12 with `"all"` accepted. `test_build_settings_accepts_planner_max_subjects` sets `planner_min_subjects` 1, so that its values 1 and 9 are accepted for their own sake (D8). |
| `tests/query/query_pipeline/processors/planning/test_subject_planning_processor_handler.py` | The helper `query_defaults` and `plan` take `planner_min_subjects`, default 1 (D9); the stage 8 tests keep their expectations. New: a sector of one filled up to 3 by similarity; a sector of 4 kept whole at a minimum of 3; a sector of exactly 3; a search that returns 2 subjects at a minimum of 3, which keeps both; equal similarities where the filling stops, by name; a minimum equal to a numeric `planner_max_subjects`; a minimum of 1 giving the sector alone; no subject found at a minimum of 3, with `NO_SUBJECT_REASON`; the same message twice at a minimum of 3. |
| `tests/ingest/ingest_pipeline/processors/tagging/test_subject_tagging_processor_handler.py` | Unchanged, and passing (Requirement 6.4). |
| `tests/query/query_pipeline/processors/retrieval/`, `rewriting/`, `reranking/` tests | Their `QueryDefaults(...)` gain `planner_min_subjects=3`; nothing else changes. |
| `tests/query/query_pipeline/shared/test_query_request.py` | `RUN_PARAMETERS` with `planner_min_subjects` after `planner_sector` (D6); a request with `planner_min_subjects` keeps it among its parameters, and the description of the run of `create_question_message` holds it. |
| `tests/query/test_query_main.py` | `test_main_refuses_a_request_before_weaviate_and_any_strategy` gains three cases, each `parameters: ` with no database and no strategy call: `{"planner_max_subjects": 1}` at the default minimum, `{"planner_min_subjects": 4, "planner_max_subjects": 3}`, `{"planner_min_subjects": 0}`. `test_main_prints_the_report_of_an_employee_and_returns_0` expects the three subjects of its stub at the default minimum: `careers_titles_and_promotions 0.47,` then `performance_and_feedback 0.36, pay_and_benefits 0.30` on the next line (D8). `test_main_passes_a_given_planner_sector_to_the_planner` adds `"planner_min_subjects": 1` to its request and keeps its expectation (D8). New: a given `planner_min_subjects` of 2 reaching the planner, shown by the `subjects:` line. |
| `tests/evals/conftest.py` | Its `QueryDefaults(...)` gains `planner_min_subjects=3`. |
| `tests/evals/test_eval_main.py` | `test_main_passes_each_parameter_to_the_settings` adds `--planner-min-subjects 1` beside `--planner-max-subjects 1` and checks it (D8). `test_main_runs_the_test_set_each_run_and_saves_a_file_per_run` expects the similarities of both subjects of its stub, `{SUBJECT: 0.52, "pay_and_benefits": 0.30}`: the search returns two, fewer than the minimum (D8). New: `--planner-min-subjects 2` reaching the settings and the `parameters` of the results file; `--planner-min-subjects 1.5` refused with the usage and exit code 2, before any strategy; `--planner-max-subjects 1` alone and `--planner-min-subjects 0`, each refused with `parameters: ` naming the key, before any strategy and any collection. |
| `tests/evals/test_results_file.py` | `planner_min_subjects` 3 in the `parameters` of a configuration and of a written file; the file saved before the vector planner read as before, without the key. |
| `tests/evals/test_eval_report.py` | `llm_planner_configuration` leaves out `planner_min_subjects` too, as the files of `evals/results/` hold no such key, and its comparison also lists `- planner_min_subjects: None → 3`. New: a configuration of the planner of stage 8, without the key, and one with 3, kept apart, the comparison listing `- planner_min_subjects: None → 3` and no difference of `planning`. |
| `tests/evals/test_run_summary.py` | The line of run parameters with `planner_sector=0.04, planner_min_subjects=3, retrieve_n=10`. |

`uv run pytest -m weaviate` is unchanged and passes (Requirement 6.7). When the suite shows another failing test, the task records it with its cause; a test that fails because of the minimum changes by D8, any other failure stops the task for a decision.

## Documentation

- `README.md` (Requirement 7.1):
  - the `parameters` list of a request: `` `planner_sector` (a number, 0 or more), `planner_min_subjects` (a whole number, 1 or more, not above a numeric `planner_max_subjects`), `retrieve_n` and `top_k` ``;
  - the paragraph of the planner: "keeps the subjects within `planner_sector` (0.04 by default) of the cosine similarity of the best one, filled up to at least `planner_min_subjects` (3 by default) in the order of similarity, at most `planner_max_subjects`; the report prints each with its similarity. A minimum above a numeric `planner_max_subjects` is refused, so the narrowest planner sets both: `"parameters": {"planner_max_subjects": 1, "planner_min_subjects": 1}`, or `--planner-max-subjects 1 --planner-min-subjects 1` in the eval.", in place of "…at most `planner_max_subjects`, with no minimum; the report prints each with its similarity.";
  - the parameters of the eval: `--planner-sector`, `--planner-min-subjects`, `--retrieve-n` and `--top-k`;
  - the cost paragraphs stay.
- `docs/PROJECT_MAP.md` (Requirement 7.2), the row of `settings.toml`: "query (with `planner_sector` and `planner_min_subjects` of `[query.defaults]`, the levers of the vector planner)", in place of "query (with `planner_sector` of `[query.defaults]`, the lever of the vector planner)".
- Docstrings (Requirement 7.3): the module and the class of the planner, as under "Components". No other docstring of `src/` or `evals/` says that the planner has no minimum.

## Known behaviour

- With nine subjects and a minimum of 3, every filtered search covers at least a third of the vocabulary; how much the filter still narrows on the query side is not measured. In the stage 9 run, 28 of the 41 search queries planned one subject and 7 planned two; at the default minimum each of them plans three, so the acceptance compares every question, not only `TOPIC_HOME_OFFICE`.
- A minimum at or above the number of subjects keeps every subject, and every chunk carries subjects of the same collection, so the subject filter then lets every chunk through: the search is in effect unfiltered.
- The results files saved before this stage hold no `planner_min_subjects`; `eval-report` shows `None` for them, and their planner had no minimum, which acts as a minimum of 1.
- The comparison plan of stage 4 runs its narrowest planner with `--planner-max-subjects 1` (stage 4 design, D13); after this stage that command is refused at the default minimum and runs as `--planner-max-subjects 1 --planner-min-subjects 1`. The stage 4 design stays as the record; the README says how.
- Two embedding requests of the same text differ slightly (`evals/EXPERIMENTS.md`, section 2), so a subject at the edge of a sector, or at the place where the filling stops, can differ between two requests of the same search query.

## Acceptance

1. `uv run pytest` and `uv run pytest -m weaviate` pass.
2. Without a model call:
   1. `uv run query '{"question": "How do promotions work?", "access_level": "employee", "parameters": {"planner_max_subjects": 1}}'` and the same with `{"planner_min_subjects": 0}` each print `parameters: ` with pydantic's message and exit with 1;
   2. `uv run python -m evals.main --help` lists `--planner-min-subjects`; `uv run python -m evals.main --planner-max-subjects 1` and `uv run python -m evals.main --planner-min-subjects 0` each print `parameters: ` and exit with 1.
3. On Yuri's word (D2), about USD 0.18 at the tokens of the stage 9 run, at most about USD 2.58 under the assumptions of "Cost":
   1. `uv run python -m evals.main --runs 1 --results evals/experiments/results-healthy-index`;
   2. the read-only comparison of D10 against `evals/experiments/results-healthy-index/2026-12-04T08-00-20Z.json`, printing the checks of Requirement 8.4.2: every search query with at least 3 planned subjects; the old planned subjects as the start of the new ones, each difference with the similarities of both files; `handbook/benefits-and-perks.md` among the candidates of `TOPIC_HOME_OFFICE`, or the subjects of its chunks; per answerable question, Recall@k, MRR and the three judge scores of both runs, with each question that lost an expected file or a score; leaks and failed questions;
   3. `uv run python -m evals.report --compare evals/experiments/results-healthy-index/2026-12-04T08-00-20Z.json <new file>`, which lists `- planner_min_subjects: None → 3`.
4. The REST API counts 388 objects in `NovaOpsChunk` and 9 in `NovaOpsSubject`.

## Requirements coverage

| Requirement | Where |
| --- | --- |
| 1.1 to 1.5 | D3; `_planned_subjects` |
| 1.6, 1.7 | D3; the handler searches as in stage 8 and returns subjects only; the tagging module is not touched |
| 2.1 to 2.3 | D6, D7; "Settings" |
| 3.1 to 3.3 | D4, D5, D7; "Settings" |
| 4.1, 4.2, 4.4, 4.5 | D1; "Unchanged" |
| 4.3 | the report of stage 8, unchanged |
| 5 | "Cost" |
| 6 | "Testing", D8, D9 |
| 7 | "Documentation" |
| 8 | "Acceptance", D2, D10 |
| Non-functional 1 to 6 | D3, D4, "Cost", "Known behaviour" |
