"""TaggedChunkText, the text of one chunk with its vector and the subjects nearest to it."""

from dataclasses import dataclass

from rag_advanced.db.collection_definition import FoundSubject


@dataclass(frozen=True)
class TaggedChunkText:
    """The text of one chunk, the vector of that text, and the subjects nearest to that vector, the most similar
    first, each with its similarity to the chunk; a value of a document's message, not a message of its own."""

    text: str
    vector: tuple[float, ...]
    subjects: tuple[FoundSubject, ...]
