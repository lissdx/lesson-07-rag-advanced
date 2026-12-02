"""The verdicts a judging strategy returns, as the model gave them."""

from dataclasses import dataclass


@dataclass(frozen=True)
class ClaimVerdict:
    """One claim of an answer and whether the kept chunks support it."""

    claim: str
    supported: bool


@dataclass(frozen=True)
class ItemVerdict:
    """The verdict on one item that the judge was given: a kept chunk or a key fact."""

    position: int  # of the item in the order it was given, from 0
    holds: bool  # the kept chunk helps answer the question / the key fact is stated


@dataclass(frozen=True)
class RefusalVerdict:
    """Whether an answer declines to answer, and the model's sentence why."""

    declines: bool
    reason: str
