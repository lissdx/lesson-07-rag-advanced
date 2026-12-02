"""Recall@k and MRR on the candidate files and on the kept files, and where each expected source drops out.

Files are counted, not chunks: a file's rank is its place in the order of the
first chunks of the files. On the candidate files a file takes its best rank
over the search queries (Requirement 5).
"""

from dataclasses import dataclass

from evals.question_set import EvalQuestion
from rag_advanced.query.query_pipeline.shared.messages.cited_answer_message import CitedAnswerMessage

DROP_OUT_STEPS = ("search", "reranker", "answer", "cited")


@dataclass(frozen=True)
class RankedFile:
    source: str
    rank: int  # from 1


@dataclass(frozen=True)
class FileListScores:
    """Recall@k and MRR of a question on one list of files."""

    k: int  # retrieve_n on the candidate files, top_k on the kept files
    files: tuple[RankedFile, ...]
    recall: int  # 1 when the question is found in the list, else 0
    mrr: float  # 1 / the best rank of an expected source in the list; 0 without one


@dataclass(frozen=True)
class RetrievalScores:
    candidate_files: FileListScores
    kept_files: FileListScores
    drop_out_points: tuple[tuple[str, str], ...]  # (expected source, one of DROP_OUT_STEPS), in the question's order


def score_retrieval(eval_question: EvalQuestion, cited_answer: CitedAnswerMessage) -> RetrievalScores:
    """Return the Recall@k, MRR and drop-out points of an answerable question from its final message."""
    parameters = cited_answer.metadata.run.parameters
    candidate_files = _candidate_files(cited_answer)
    kept_files = _ranked_files(chunk.source for chunk in cited_answer.reranking.kept)
    candidate_sources = {ranked.source for ranked in candidate_files}
    kept_sources = {ranked.source for ranked in kept_files}
    cited_sources = set(cited_answer.citations.sources)
    drop_out_points = tuple(
        (source, _drop_out_point(source, candidate_sources, kept_sources, cited_sources))
        for source in eval_question.expected_sources
    )
    return RetrievalScores(
        candidate_files=_scores(eval_question, candidate_files, parameters.retrieve_n),
        kept_files=_scores(eval_question, kept_files, parameters.top_k),
        drop_out_points=drop_out_points,
    )


def _candidate_files(cited_answer: CitedAnswerMessage) -> tuple[RankedFile, ...]:
    """Each file of the candidates at its best rank over the search queries; ties in the order of first appearance."""
    best_ranks: dict[str, int] = {}
    for retrieved in cited_answer.search_queries:
        for ranked in _ranked_files(chunk.source for chunk in retrieved.candidates):
            best_ranks[ranked.source] = min(best_ranks.get(ranked.source, ranked.rank), ranked.rank)
    appearance = {source: index for index, source in enumerate(best_ranks)}
    ordered = sorted(best_ranks.items(), key=lambda item: (item[1], appearance[item[0]]))
    return tuple(RankedFile(source, rank) for source, rank in ordered)


def _ranked_files(sources) -> tuple[RankedFile, ...]:
    """The files of a list of chunks in the order of their first chunk, ranked from 1."""
    return tuple(RankedFile(source, rank) for rank, source in enumerate(dict.fromkeys(sources), start=1))


def _scores(eval_question: EvalQuestion, files: tuple[RankedFile, ...], k: int) -> FileListScores:
    ranks = {ranked.source: ranked.rank for ranked in files}
    expected_ranks = [ranks[source] for source in eval_question.expected_sources if source in ranks]
    if eval_question.category == "cross_source":
        found = len(expected_ranks) == len(eval_question.expected_sources)
    else:
        found = bool(expected_ranks)
    mrr = 1 / min(expected_ranks) if expected_ranks else 0.0
    return FileListScores(k=k, files=files, recall=int(found), mrr=mrr)


def _drop_out_point(source: str, candidate_sources: set[str], kept_sources: set[str], cited_sources: set[str]) -> str:
    if source not in candidate_sources:
        return "search"
    if source not in kept_sources:
        return "reranker"
    if source not in cited_sources:
        return "answer"
    return "cited"
