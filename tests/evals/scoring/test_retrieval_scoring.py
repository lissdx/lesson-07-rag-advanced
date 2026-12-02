"""Tests of Recall@k, MRR and the drop-out points, from fixed final messages."""

import pytest

from evals.question_set import EvalQuestion
from evals.scoring.retrieval_scoring import RankedFile, score_retrieval


def eval_question(*expected_sources: str, category: str = "single_fact") -> EvalQuestion:
    return EvalQuestion(
        line_number=1,
        question_id="TEST",
        access_level="employee",
        question="How much severance do I get?",
        expect_refusal=False,
        key_facts=("The base is 4 weeks of pay",),
        expected_sources=expected_sources,
        category=category,
        updated=None,
    )


def test_score_retrieval_ranks_a_file_at_its_best_rank_among_the_search_queries(create_cited_answer):
    message = create_cited_answer(
        search_queries=(("h/a.md", "h/b.md", "h/c.md", "h/x.md"), ("h/d.md", "h/x.md")), kept=(), cited=()
    )
    scores = score_retrieval(eval_question("h/x.md"), message)
    assert scores.candidate_files.files == (
        RankedFile("h/a.md", 1),
        RankedFile("h/d.md", 1),
        RankedFile("h/b.md", 2),
        RankedFile("h/x.md", 2),
        RankedFile("h/c.md", 3),
    )
    assert scores.candidate_files.recall == 1
    assert scores.candidate_files.mrr == 0.5


def test_score_retrieval_counts_a_file_once_at_its_first_chunk(create_cited_answer):
    message = create_cited_answer(
        search_queries=(("h/a.md", "h/a.md", "h/b.md"),), kept=("h/b.md", "h/b.md", "h/a.md"), cited=()
    )
    scores = score_retrieval(eval_question("h/b.md"), message)
    assert scores.candidate_files.files == (RankedFile("h/a.md", 1), RankedFile("h/b.md", 2))
    assert scores.kept_files.files == (RankedFile("h/b.md", 1), RankedFile("h/a.md", 2))
    assert scores.kept_files.mrr == 1.0


@pytest.mark.parametrize(
    ("category", "recall"),
    [("single_fact", 1), ("recency", 1), ("cross_source", 0)],
)
def test_score_retrieval_finds_any_expected_source_or_all_by_category(create_cited_answer, category, recall):
    message = create_cited_answer(search_queries=(("h/a.md", "h/b.md"),), kept=("h/b.md",), cited=())
    scores = score_retrieval(eval_question("h/b.md", "h/z.md", category=category), message)
    assert scores.candidate_files.recall == recall
    assert scores.kept_files.recall == recall
    assert scores.candidate_files.mrr == 0.5
    assert scores.kept_files.mrr == 1.0


def test_score_retrieval_finds_a_cross_source_question_with_all_its_sources(create_cited_answer):
    message = create_cited_answer(search_queries=(("h/a.md", "h/b.md"),), kept=("h/b.md", "h/a.md"), cited=())
    scores = score_retrieval(eval_question("h/a.md", "h/b.md", category="cross_source"), message)
    assert scores.candidate_files.recall == 1
    assert scores.kept_files.recall == 1
    assert scores.kept_files.mrr == 1.0


def test_score_retrieval_takes_k_from_the_run_parameters(create_cited_answer):
    message = create_cited_answer(retrieve_n=20, top_k=5)
    scores = score_retrieval(eval_question("handbook/severance.md"), message)
    assert scores.candidate_files.k == 20
    assert scores.kept_files.k == 5


def test_score_retrieval_without_a_candidate_gives_zero(create_cited_answer):
    message = create_cited_answer(search_queries=((),), kept=(), cited=())
    scores = score_retrieval(eval_question("h/a.md"), message)
    assert scores.candidate_files.files == ()
    assert scores.kept_files.files == ()
    assert (scores.candidate_files.recall, scores.candidate_files.mrr) == (0, 0.0)
    assert (scores.kept_files.recall, scores.kept_files.mrr) == (0, 0.0)
    assert scores.drop_out_points == (("h/a.md", "search"),)


def test_score_retrieval_records_the_drop_out_point_of_each_expected_source(create_cited_answer):
    message = create_cited_answer(
        search_queries=(("h/b.md", "h/c.md", "h/d.md"),), kept=("h/c.md", "h/d.md"), cited=("h/d.md",)
    )
    scores = score_retrieval(eval_question("h/a.md", "h/b.md", "h/c.md", "h/d.md", category="cross_source"), message)
    assert scores.drop_out_points == (
        ("h/a.md", "search"),
        ("h/b.md", "reranker"),
        ("h/c.md", "answer"),
        ("h/d.md", "cited"),
    )
