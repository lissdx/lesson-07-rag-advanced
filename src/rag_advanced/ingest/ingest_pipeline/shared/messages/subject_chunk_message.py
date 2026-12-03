"""SubjectChunkMessage, one subject with the text its vector is made of."""

from dataclasses import dataclass

from yapypl import Message


@dataclass(frozen=True)
class SubjectChunkMessage(Message):
    """A subject with the text whose embedding is its vector."""

    name: str
    description: str
    text: str
