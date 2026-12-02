"""Tests of the access check: no chunk outside the groups of the access level reaches the reranker or the answer."""

from evals.scoring.access_checking import Leak, find_leaks


def test_find_leaks_finds_none_for_an_employee_reading_the_handbook(create_cited_answer):
    message = create_cited_answer(search_queries=(("handbook/severance.md", "handbook/moonlighting.md"),))
    assert find_leaks(message) == ()


def test_find_leaks_finds_none_for_a_manager_reading_the_manager_playbook(create_cited_answer):
    message = create_cited_answer(
        search_queries=(("manager_playbook/promotion.md", "handbook/severance.md"),),
        kept=("manager_playbook/promotion.md",),
        access_level="manager",
    )
    assert find_leaks(message) == ()


def test_find_leaks_finds_a_manager_candidate_and_a_manager_kept_chunk_for_an_employee(create_cited_answer):
    message = create_cited_answer(
        search_queries=(("handbook/severance.md", "manager_playbook/promotion.md"),),
        kept=("manager_playbook/1-1s.md",),
    )
    assert find_leaks(message) == (
        Leak("manager_playbook/promotion.md", "manager", "candidate"),
        Leak("manager_playbook/1-1s.md", "manager", "kept"),
    )
