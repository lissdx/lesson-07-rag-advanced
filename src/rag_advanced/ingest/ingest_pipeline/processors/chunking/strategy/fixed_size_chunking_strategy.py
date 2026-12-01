"""FixedSizeChunkingStrategy, windows of a fixed number of units with an overlap: Chonkie's TokenChunker."""

from chonkie import TokenChunker

from rag_advanced.ingest.ingest_pipeline.processors.chunking.strategy.chunking_strategy import ChunkingStrategy
from rag_advanced.settings import IngestChunkingFixedSize


class FixedSizeChunkingStrategy(ChunkingStrategy):
    """Cuts the text into windows of `chunk_size` units, `chunk_overlap` of them repeated in the next window."""

    def __init__(self, fixed_size_settings: IngestChunkingFixedSize) -> None:
        # The keys of [ingest.chunking.fixed_size] are TokenChunker's own parameters.
        self._chunker = TokenChunker(**fixed_size_settings.model_dump())

    def chunk(self, document_text: str) -> list[str]:
        return [chunk.text for chunk in self._chunker.chunk(document_text)]
