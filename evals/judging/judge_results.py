"""What a judge and the refusal check return, and the rule that turns verdicts per item into a score (design D7)."""

from collections.abc import Sequence
from dataclasses import dataclass

from evals.judging.verdicts import ItemVerdict

JUDGE_NAMES = ("faithfulness", "context_relevance", "completeness")  # the three judges, in this order everywhere
REFUSAL_CHECK_NAME = "refusal"


@dataclass(frozen=True)
class JudgeResult:
    """The score of one judge for one answer, with what failed; a missing score carries its reason."""

    score: float | None  # from 0 to 1; None: missing
    missing_reason: str | None
    item_count: int  # claims, kept chunks or key facts judged
    failed_items: tuple[str, ...]  # claims not supported, sources of kept chunks that do not help, key facts not stated


@dataclass(frozen=True)
class RefusalResult:
    """Whether the answer to a refusal question refused; a missing verdict carries its reason."""

    refused: bool | None  # None: missing
    reason: str | None  # the model's sentence
    missing_reason: str | None


def create_missing_judge_result(missing_reason: str) -> JudgeResult:
    """Return the result of a judge that gave no score, with the reason."""
    return JudgeResult(score=None, missing_reason=missing_reason, item_count=0, failed_items=())


def create_item_judge_result(verdicts: Sequence[ItemVerdict], item_names: Sequence[str], id_prefix: str) -> JudgeResult:
    """Return the score of verdicts per item: the share of items that hold.

    A verdict for a position outside the items is dropped; a repeated verdict
    keeps its first; an item without a verdict leaves the score missing, naming
    its id (`<id_prefix><position + 1>`, as the model was given it).
    """
    if not item_names:
        raise ValueError("a judge needs at least one item to judge")
    holds_by_position: dict[int, bool] = {}
    for verdict in verdicts:
        if 0 <= verdict.position < len(item_names):
            holds_by_position.setdefault(verdict.position, verdict.holds)
    for position in range(len(item_names)):
        if position not in holds_by_position:
            return create_missing_judge_result(f"no verdict for {id_prefix}{position + 1}")
    failed_items = tuple(item_names[position] for position in range(len(item_names)) if not holds_by_position[position])
    return JudgeResult(
        score=(len(item_names) - len(failed_items)) / len(item_names),
        missing_reason=None,
        item_count=len(item_names),
        failed_items=failed_items,
    )
