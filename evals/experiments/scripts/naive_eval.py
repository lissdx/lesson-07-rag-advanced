"""Naive RAG through the eval: no planner, no rewriting, no reranker; same answer step, same judges.

The query pipeline and the eval are used as they are, with two strategies swapped:
- subject planning picks no subject, so retrieval has no subject filter (access and recency filters stay);
- reranking keeps the first top_k candidates in retrieval (vector) order.
The run configuration names these two steps "none (naive)", so eval-report keeps the runs apart.
Results files go to the given folder, never to evals/results/.

    uv run python naive_eval.py <collection> <results folder> <runs> [naive | no-planner | vector-planner] [<questions>]

The mode no-planner swaps only the subject planning and keeps the real reranker. The mode vector-planner swaps
the subject planning for VectorSubjectPlanning (vector_planning.py) and keeps the real reranker.
"""

import sys
from collections.abc import Sequence
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))  # the repository root, where the package evals lives

from openai import DefaultHttpxClient  # noqa: E402
from openai import OpenAI as OpenAIClient

from evals.main import create_answer_judges, run_question_set
from evals.question_set import load_question_set
from evals.results_file import StepModel, create_run_configuration, write_results_file
from evals.run_summary import format_run_summary
from evals.token_counting import TokenCounter
from rag_advanced.db.chunk_database import ChunkDatabase
from rag_advanced.db.collection_definition import FoundChunk
from rag_advanced.query.main import create_query_strategies
from rag_advanced.query.query_pipeline.processors.planning.strategy.subject_planning_strategy import (
    SubjectPlanningStrategy,
)
from rag_advanced.query.query_pipeline.processors.reranking.strategy.reranking_strategy import RerankingStrategy
from rag_advanced.settings import apply_parameters, load_secrets, load_settings
import weaviate  # noqa: E402
from vector_planning import VectorSubjectPlanning  # noqa: E402

NAIVE = StepModel("none (naive)", None)
VECTOR_PLANNING = StepModel("vector: NovaOpsSubject, sector 0.04", None)


class NoSubjectPlanning(SubjectPlanningStrategy):
    def plan(self, search_query: str, max_subjects: int) -> tuple[str, ...]:
        return ()


class RetrievalOrderReranking(RerankingStrategy):
    def rerank(self, question: str, candidates: Sequence[FoundChunk], top_k: int) -> tuple[str, ...]:
        return tuple(chunk.chunk_id for chunk in candidates[:top_k])


collection_name = sys.argv[1]
results_folder = Path(sys.argv[2])
runs = int(sys.argv[3])
mode = sys.argv[4] if len(sys.argv) > 4 else "naive"
questions_file = Path(sys.argv[5]) if len(sys.argv) > 5 else None
swapped_steps = ("planning", "reranking") if mode == "naive" else ("planning",)
results_folder.mkdir(parents=True, exist_ok=True)

file_settings = load_settings()
eval_parameters = {"weaviate_collection": collection_name, "results": results_folder, "runs": runs}
if questions_file is not None:
    eval_parameters["questions"] = questions_file
settings = apply_parameters(file_settings, "evals", eval_parameters)
load_secrets(settings.base_dir)
checked_questions = load_question_set(settings, {})

with ChunkDatabase(settings.weaviate) as chunk_database:
    configuration = create_run_configuration(settings, chunk_database.count_chunks())
    planning_label = VECTOR_PLANNING if mode == "vector-planner" else NAIVE
    configuration = replace(
        configuration,
        query_steps=tuple(
            (name, (planning_label if name == "planning" else NAIVE) if name in swapped_steps else model)
            for name, model in configuration.query_steps
        ),
    )
    token_counter = TokenCounter()
    http_client = DefaultHttpxClient(event_hooks={"response": [token_counter.count_response]})
    subject_client = weaviate.connect_to_local() if mode == "vector-planner" else None
    with OpenAIClient(http_client=http_client) as openai_client:
        planning = (
            VectorSubjectPlanning(openai_client, settings.embedding.model, subject_client)
            if mode == "vector-planner"
            else NoSubjectPlanning()
        )
        query_strategies = replace(
            create_query_strategies(settings, openai_client, chunk_database), subject_planning=planning
        )
        if mode == "naive":
            query_strategies = replace(query_strategies, reranking=RetrievalOrderReranking())
        answer_judges = create_answer_judges(settings, openai_client)
        for run_number in range(1, runs + 1):
            run_result = run_question_set(
                settings, configuration, checked_questions, query_strategies, answer_judges, token_counter
            )
            path = write_results_file(run_result, results_folder)
            print(format_run_summary(run_result, path, run_number, runs))
            print()
    if subject_client is not None:
        subject_client.close()
