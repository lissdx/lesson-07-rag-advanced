"""Tests of RefusalChecker with stub strategies: refused, not refused, and missing."""

import openai

from evals.judging.refusal.refusal_checker import RefusalChecker
from evals.judging.refusal.strategy.refusal_checking_strategy import RefusalCheckingStrategy
from evals.judging.verdicts import RefusalVerdict

REFUSAL = "The documents do not answer what NovaOps' AWS bill was."


class StubRefusalCheckingStrategy(RefusalCheckingStrategy):
    """Returns the given verdict and records what it was given in `requests`."""

    def __init__(self, verdict: RefusalVerdict | None) -> None:
        self.verdict = verdict
        self.requests: list[tuple] = []

    def check(self, question, answer):
        self.requests.append((question, answer))
        return self.verdict


class FailingRefusalCheckingStrategy(RefusalCheckingStrategy):
    def check(self, question, answer):
        raise openai.OpenAIError("the connection to OpenAI was lost")


def test_refusal_checker_returns_a_refusal_with_the_model_sentence(create_cited_answer):
    strategy = StubRefusalCheckingStrategy(RefusalVerdict(True, "The answer says the documents do not answer it."))
    message = create_cited_answer(kept=(), cited=(), answer=REFUSAL)
    result = RefusalChecker(strategy).check(message)
    assert (result.refused, result.reason, result.missing_reason) == (
        True,
        "The answer says the documents do not answer it.",
        None,
    )
    assert strategy.requests == [(message.metadata.question, REFUSAL)]


def test_refusal_checker_returns_no_refusal_for_an_answer(create_cited_answer):
    strategy = StubRefusalCheckingStrategy(RefusalVerdict(False, "The answer gives the severance."))
    assert RefusalChecker(strategy).check(create_cited_answer()).refused is False


def test_refusal_checker_leaves_the_verdict_missing_when_the_model_refused(create_cited_answer):
    result = RefusalChecker(StubRefusalCheckingStrategy(None)).check(create_cited_answer())
    assert (result.refused, result.missing_reason) == (None, "the model refused")


def test_refusal_checker_leaves_the_verdict_missing_when_the_model_call_fails(create_cited_answer):
    result = RefusalChecker(FailingRefusalCheckingStrategy()).check(create_cited_answer())
    assert (result.refused, result.missing_reason) == (None, "OpenAI: the connection to OpenAI was lost")
