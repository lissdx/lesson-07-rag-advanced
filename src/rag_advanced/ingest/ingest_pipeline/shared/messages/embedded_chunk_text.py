"""EmbeddedChunkText, the text of one chunk with the vector of that text."""

from dataclasses import dataclass


@dataclass(frozen=True)
class EmbeddedChunkText:
    """The text of one chunk and the vector the embedding model computed from it; a value of a document's
    message, not a message of its own."""

    text: str
    vector: tuple[float, ...]
