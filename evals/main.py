"""The command eval: runs the query pipeline over the test set, scores every answer and saves each run.

    uv run python -m evals.main                                   # the settings of settings.toml, 3 runs
    uv run python -m evals.main --top-k 5                         # one lever changed
    uv run python -m evals.main --weaviate-collection <name>      # an experiment's collection

Each run answers every question with the pipeline of query, built anew for the
question; computes Recall@k, MRR and the drop-out points; checks the access of
every chunk; asks the three judges (answerable questions) or the refusal check
(refusal questions); and saves one results file. It calls OpenAI: the calls of
query per question, and up to three judge calls or one refusal check call.
"""

import argparse
import sys
import tomllib
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import anyio
from openai import DefaultHttpxClient, OpenAIError
from openai import OpenAI as OpenAIClient
from pydantic import ValidationError
from yapypl import PipelineRunError

from evals.eval_pipeline.collector.eval_answer_collector_handler import EvalAnswerCollectorHandler
from evals.eval_pipeline.feeder.eval_question_feeder_handler import EvalQuestionFeederHandler
from evals.judging.completeness.completeness_judge import CompletenessJudge
from evals.judging.completeness.strategy.completeness_judging_strategy_factory import (
    CompletenessJudgingStrategyFactory,
)
from evals.judging.context_relevance.context_relevance_judge import ContextRelevanceJudge
from evals.judging.context_relevance.strategy.context_relevance_judging_strategy_factory import (
    ContextRelevanceJudgingStrategyFactory,
)
from evals.judging.faithfulness.faithfulness_judge import FaithfulnessJudge
from evals.judging.faithfulness.strategy.faithfulness_judging_strategy_factory import (
    FaithfulnessJudgingStrategyFactory,
)
from evals.judging.refusal.refusal_checker import RefusalChecker
from evals.judging.refusal.strategy.refusal_checking_strategy_factory import RefusalCheckingStrategyFactory
from evals.question_set import EvalQuestion, QuestionSetError, load_question_set
from evals.results_file import (
    QuestionFailure,
    QuestionResult,
    RunConfiguration,
    RunResult,
    create_run_configuration,
    write_results_file,
)
from evals.run_summary import format_run_summary
from evals.scoring.access_checking import find_leaks
from evals.scoring.retrieval_scoring import score_retrieval
from evals.token_counting import TokenCounter
from rag_advanced.db.chunk_database import ChunkDatabase
from rag_advanced.db.collection_definition import (
    CollectionKind,
    CollectionStateKind,
    collection_name_of,
    collection_parameter_name,
)
from rag_advanced.db.collection_hints import differing_collection_note, empty_collection_hint, missing_collection_hint
from rag_advanced.db.subject_database import SubjectDatabase
from rag_advanced.db.weaviate_database import DatabaseUnavailableError
from rag_advanced.doctor.main import RUN_WEAVIATE_UP
from rag_advanced.query.main import (
    CheckedSubjectCollection,
    QueryStrategies,
    SubjectCollectionError,
    check_subject_collection,
    create_query_pipeline,
    create_query_strategies,
)
from rag_advanced.query.query_pipeline.shared.query_request import (
    AccessSettingsError,
    QueryRequest,
    check_access_settings,
)
from rag_advanced.settings import QueryDefaults, Settings, apply_parameters, load_secrets, load_settings

_FILL_ENV = "Copy .env.example to .env and fill it in."


@dataclass(frozen=True)
class AnswerJudges:
    """The three judges of an answer and the refusal check, each holding its strategy."""

    faithfulness: FaithfulnessJudge
    context_relevance: ContextRelevanceJudge
    completeness: CompletenessJudge
    refusal: RefusalChecker


def main() -> int:
    given_parameters = vars(_parse_arguments())
    run_parameters = {name: value for name, value in given_parameters.items() if name in QueryDefaults.model_fields}
    eval_parameters = {name: value for name, value in given_parameters.items() if name not in run_parameters}
    try:
        file_settings = load_settings()
        check_access_settings(file_settings.access)
    except (FileNotFoundError, tomllib.TOMLDecodeError, ValidationError, AccessSettingsError) as error:
        print(f"settings: {error}", file=sys.stderr)
        return 1
    try:
        settings = apply_parameters(apply_parameters(file_settings, "query", run_parameters), "evals", eval_parameters)
    except ValidationError as error:
        print(f"parameters: {error}", file=sys.stderr)
        return 1
    try:
        load_secrets(settings.base_dir)
    except (FileNotFoundError, RuntimeError) as error:
        print(f"secrets: {error}\n{_FILL_ENV}", file=sys.stderr)
        return 1
    try:
        checked_questions = load_question_set(settings, run_parameters)
    except QuestionSetError as error:
        print("\n".join([f"test set: {error.path}", *error.problems]), file=sys.stderr)
        return 1
    production_collection_name = collection_name_of(file_settings.weaviate, CollectionKind.CHUNKS)
    production_subject_collection_name = collection_name_of(file_settings.weaviate, CollectionKind.SUBJECTS)
    runs = settings.evals.defaults.runs
    leak_count = 0
    try:
        with (
            ChunkDatabase(settings.weaviate) as chunk_database,
            SubjectDatabase(settings.weaviate) as subject_database,
        ):
            stop_text = _collection_stop_text(chunk_database, production_collection_name)
            if stop_text is not None:
                print(stop_text, file=sys.stderr)
                return 1
            try:
                checked_subject_collection = check_subject_collection(
                    subject_database, production_subject_collection_name
                )
            except SubjectCollectionError as error:
                print(error, file=sys.stderr)
                return 1
            configuration = create_run_configuration(settings, chunk_database.count_chunks())
            token_counter = TokenCounter()
            http_client = DefaultHttpxClient(event_hooks={"response": [token_counter.count_response]})
            with OpenAIClient(http_client=http_client) as openai_client:
                query_strategies = create_query_strategies(settings, openai_client, chunk_database)
                answer_judges = create_answer_judges(settings, openai_client)
                for run_number in range(1, runs + 1):
                    run_result = run_question_set(
                        settings,
                        configuration,
                        checked_questions,
                        query_strategies,
                        checked_subject_collection,
                        answer_judges,
                        token_counter,
                    )
                    path = write_results_file(run_result, settings.evals.defaults.results)
                    print(format_run_summary(run_result, _shown_path(path), run_number, runs))
                    print()
                    leak_count += sum(len(result.leaks) for result in run_result.question_results)
    except DatabaseUnavailableError as error:
        print(f"{error}\n{RUN_WEAVIATE_UP}", file=sys.stderr)
        return 1
    if leak_count:
        print(f"leaks found: {leak_count}; see the results files", file=sys.stderr)
        return 1
    return 0


def create_answer_judges(settings: Settings, openai_client: OpenAIClient) -> AnswerJudges:
    """Return the three judges and the refusal check, each with the strategy of its factory."""
    return AnswerJudges(
        faithfulness=FaithfulnessJudge(FaithfulnessJudgingStrategyFactory.create(settings, openai_client)),
        context_relevance=ContextRelevanceJudge(ContextRelevanceJudgingStrategyFactory.create(settings, openai_client)),
        completeness=CompletenessJudge(CompletenessJudgingStrategyFactory.create(settings, openai_client)),
        refusal=RefusalChecker(RefusalCheckingStrategyFactory.create(settings, openai_client)),
    )


def run_question_set(
    settings: Settings,
    configuration: RunConfiguration,
    checked_questions: Sequence[tuple[EvalQuestion, QueryRequest]],
    query_strategies: QueryStrategies,
    checked_subject_collection: CheckedSubjectCollection,
    answer_judges: AnswerJudges,
    token_counter: TokenCounter,
) -> RunResult:
    """Return one run over every question, in the order of the test set, with the tokens it spent."""
    started = datetime.now(UTC).replace(microsecond=0)
    question_results = tuple(
        evaluate_question(
            eval_question, query_request, settings, query_strategies, checked_subject_collection, answer_judges
        )
        for eval_question, query_request in checked_questions
    )
    ended = datetime.now(UTC).replace(microsecond=0)
    return RunResult(started, ended, configuration, token_counter.take(), question_results)


def evaluate_question(
    eval_question: EvalQuestion,
    query_request: QueryRequest,
    settings: Settings,
    query_strategies: QueryStrategies,
    checked_subject_collection: CheckedSubjectCollection,
    answer_judges: AnswerJudges,
) -> QuestionResult:
    """Return what the eval found for one question; a failed step is recorded, a lost Weaviate is raised."""
    pipeline = create_query_pipeline(
        settings,
        EvalQuestionFeederHandler(query_request, settings),
        EvalAnswerCollectorHandler(),
        query_strategies,
        checked_subject_collection,
    )
    try:
        cited_answer = anyio.run(pipeline.run)
    except PipelineRunError as error:
        cause = error.__cause__
        if isinstance(cause, DatabaseUnavailableError):
            raise cause from error
        failure = QuestionFailure(step=str(error), reason=_failure_reason(cause, error))
        return QuestionResult(eval_question, failure, None, None, None, None, ())
    leaks = find_leaks(cited_answer)
    if eval_question.expect_refusal:
        refusal_result = answer_judges.refusal.check(cited_answer)
        return QuestionResult(eval_question, None, cited_answer, None, None, refusal_result, leaks)
    judge_results = {
        "faithfulness": answer_judges.faithfulness.judge(cited_answer),
        "context_relevance": answer_judges.context_relevance.judge(cited_answer),
        "completeness": answer_judges.completeness.judge(cited_answer, eval_question.key_facts),
    }
    retrieval_scores = score_retrieval(eval_question, cited_answer)
    return QuestionResult(eval_question, None, cited_answer, retrieval_scores, judge_results, None, leaks)


def _collection_stop_text(chunk_database: ChunkDatabase, production_collection_name: str) -> str | None:
    """What to print when the measured collection cannot be measured: not matching, or empty; None when it can."""
    state = chunk_database.check_collection()
    name = state.collection_name
    if state.kind is CollectionStateKind.MISSING:
        return f"{state.message}\n{missing_collection_hint(CollectionKind.CHUNKS, name, production_collection_name)}"
    if state.kind is CollectionStateKind.DIFFERING:
        return f"{state.message}\n{differing_collection_note(CollectionKind.CHUNKS, name)}"
    if chunk_database.count_chunks() == 0:
        return f"collection {name} holds no chunk\n{empty_collection_hint(CollectionKind.CHUNKS, name)}"
    return None


def _failure_reason(cause: BaseException | None, error: PipelineRunError) -> str:
    if isinstance(cause, OpenAIError):
        return f"OpenAI: {cause}"
    if cause is None:
        return str(error)
    return f"{type(cause).__name__}: {cause}"


def _shown_path(path: Path) -> Path:
    """The path of a results file relative to the current folder when it lies under it."""
    try:
        return path.relative_to(Path.cwd())
    except ValueError:
        return path


def _all_or_number(text: str) -> Any:
    """`all`, or a number; any other text is passed on, for the settings module to refuse."""
    return int(text) if text.isdigit() else text


def _parse_arguments() -> argparse.Namespace:
    """The given parameters only: argparse leaves out the ones not given, which keep their settings.toml values."""
    parser = argparse.ArgumentParser(
        prog="eval",
        description="Run the query pipeline over the test set, score every answer, and save one results file per run.",
        argument_default=argparse.SUPPRESS,
    )
    parser.add_argument("--search", help="vector or hybrid ([query.defaults])")
    parser.add_argument("--rewriting", action=argparse.BooleanOptionalAction, help="query rewriting ([query.defaults])")
    parser.add_argument("--rewriting-max-queries", type=int, help="most search queries of the rewriting ([query.defaults])")
    parser.add_argument("--planner-max-subjects", type=_all_or_number, help="all, or a number ([query.defaults])")
    parser.add_argument(
        "--planner-sector",
        type=float,
        help="subjects within this similarity of the best one; 0 or more ([query.defaults])",
    )
    parser.add_argument(
        "--planner-min-subjects",
        type=int,
        help="subjects the planner keeps at least; 1 or more, not above a numeric --planner-max-subjects "
        "([query.defaults])",
    )
    parser.add_argument("--retrieve-n", type=int, help="candidates per search query ([query.defaults])")
    parser.add_argument("--top-k", type=int, help="chunks the reranker keeps ([query.defaults])")
    parser.add_argument("--questions", type=Path, help="the test set ([evals.defaults])")
    parser.add_argument("--results", type=Path, help="the folder of the results files ([evals.defaults])")
    parser.add_argument("--runs", type=int, help="runs of the configuration ([evals.defaults])")
    parser.add_argument(
        "--weaviate-collection",
        dest=collection_parameter_name(CollectionKind.CHUNKS),
        metavar="NAME",
        help="the chunk collection to measure ([weaviate.collections] chunks); without it, the production collection",
    )
    return parser.parse_args()


if __name__ == "__main__":
    sys.exit(main())
