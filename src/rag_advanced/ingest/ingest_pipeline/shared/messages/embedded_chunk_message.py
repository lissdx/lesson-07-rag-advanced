"""EmbeddedChunkMessage, a chunk with its vector."""

from dataclasses import dataclass

from yapypl import Message

from rag_advanced.ingest.ingest_pipeline.shared.messages.chunk_message import ChunkMessage


@dataclass(frozen=True)
class EmbeddedChunkMessage(Message):
    """A chunk and the vector the embedding model computed from its text."""

    chunk: ChunkMessage
    vector: tuple[float, ...]
