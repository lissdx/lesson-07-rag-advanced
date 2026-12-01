"""SentencePackingChunkingStrategy, whole sentences packed up to a size limit: Chonkie's SentenceChunker."""

from chonkie import SentenceChunker

from rag_advanced.ingest.ingest_pipeline.processors.chunking.strategy.chunking_strategy import ChunkingStrategy
from rag_advanced.settings import IngestChunkingSentencePacking


class SentencePackingChunkingStrategy(ChunkingStrategy):
    """Cuts the text at sentence delimiters and packs whole sentences into chunks of at most `chunk_size` units."""

    def __init__(self, sentence_packing_settings: IngestChunkingSentencePacking) -> None:
        # The keys of [ingest.chunking.sentence_packing] are SentenceChunker's own parameters;
        # the settings hold `delim` as a tuple, Chonkie takes a list.
        parameters = sentence_packing_settings.model_dump()
        parameters["delim"] = list(parameters["delim"])
        self._chunker = SentenceChunker(**parameters)

    def chunk(self, document_text: str) -> list[str]:
        return [chunk.text for chunk in self._chunker.chunk(document_text)]
