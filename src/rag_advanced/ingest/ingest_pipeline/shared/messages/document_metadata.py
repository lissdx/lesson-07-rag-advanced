"""DocumentMetadata, what a document's frontmatter and file say about it."""

from dataclasses import dataclass
from datetime import date

from rag_advanced.db.collection_definition import Audience


@dataclass(frozen=True)
class DocumentMetadata:
    """The metadata every chunk of a document carries."""

    source: str  # "<corpus>/<file>", the form of expected_source in the eval set
    corpus: str
    audience: Audience
    last_updated: date
