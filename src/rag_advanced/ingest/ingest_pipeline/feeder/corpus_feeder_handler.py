"""CorpusFeederHandler, which reads the documents of the corpora with their frontmatter."""

import re
from collections.abc import Iterator
from datetime import date
from pathlib import Path

from yapypl import FeederHandler

from rag_advanced.db.collection_definition import Audience
from rag_advanced.ingest.ingest_pipeline.shared.messages.document_message import DocumentMessage
from rag_advanced.ingest.ingest_pipeline.shared.messages.document_metadata import DocumentMetadata
from rag_advanced.settings import IngestDefaults

_FRONTMATTER_FENCE = "---"
_FRONTMATTER_KEYS = ("last_updated", "corpus", "audience")
_DATE_FORM = re.compile(r"\d{4}-\d{2}-\d{2}")


class DocumentFormatError(Exception):
    """One or more documents cannot be read; one line per problem, "<source>: <what is wrong>"."""

    def __init__(self, problems: list[str]) -> None:
        super().__init__("\n".join(problems))
        self.problems = tuple(problems)


class CorpusFeederHandler(FeederHandler[DocumentMessage]):
    """Gives one message per document of every corpus folder, after every document has been checked."""

    def __init__(self, ingest_defaults_settings: IngestDefaults) -> None:
        super().__init__(name="documents", description="reads the documents of the corpora with their frontmatter")
        self._source_folder = ingest_defaults_settings.source

    def produce(self) -> Iterator[DocumentMessage]:
        """Read and check every document first; raise one DocumentFormatError, or yield them in the order of sources."""
        paths = _document_paths(self._source_folder)
        if not paths:
            raise DocumentFormatError([f"{self._source_folder}: no document found"])
        messages: list[DocumentMessage] = []
        problems: list[str] = []
        for path in paths:
            message, document_problems = _read_document(path)
            problems.extend(document_problems)
            if message is not None:
                messages.append(message)
        if problems:
            raise DocumentFormatError(problems)
        yield from messages


def _document_paths(source_folder: Path) -> list[Path]:
    """The `*.md` files directly in each folder directly under the source folder, by folder and file name."""
    if not source_folder.is_dir():
        return []
    corpus_folders = sorted(path for path in source_folder.iterdir() if path.is_dir())
    return [path for folder in corpus_folders for path in sorted(folder.glob("*.md")) if path.is_file()]


def _read_document(path: Path) -> tuple[DocumentMessage | None, list[str]]:
    """The document's message, or None, and the problems of the document."""
    corpus_folder = path.parent.name
    source = f"{corpus_folder}/{path.name}"
    lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
    if not lines or lines[0].strip() != _FRONTMATTER_FENCE:
        return None, [f"{source}: no frontmatter"]
    closing = next((index for index in range(1, len(lines)) if lines[index].strip() == _FRONTMATTER_FENCE), None)
    if closing is None:
        return None, [f"{source}: no frontmatter"]

    problems: list[str] = []
    values: dict[str, str] = {}
    for line_number, line in enumerate(lines[1:closing], start=2):
        if not line.strip():
            continue
        key, separator, value = line.strip().partition(": ")
        if not separator:
            problems.append(f'{source}: frontmatter line {line_number} is not "key: value"')
            continue
        values[key.strip()] = value.strip()
    problems.extend(f"{source}: frontmatter has no {key!r}" for key in _FRONTMATTER_KEYS if key not in values)
    problems.extend(f"{source}: frontmatter key {key!r} is not allowed" for key in values if key not in _FRONTMATTER_KEYS)

    last_updated = _date_of(values.get("last_updated"))
    if "last_updated" in values and last_updated is None:
        problems.append(f"{source}: last_updated {values['last_updated']!r} is not a date YYYY-MM-DD")
    corpus = values.get("corpus")
    if corpus is not None and corpus != corpus_folder:
        problems.append(f"{source}: corpus {corpus!r} is not the folder {corpus_folder!r}")
    audience = values.get("audience")
    audience_names = [member.value for member in Audience]
    if audience is not None and audience not in audience_names:
        problems.append(f"{source}: audience {audience!r} is not one of {', '.join(audience_names)}")

    text = "".join(lines[closing + 1 :]).lstrip("\r\n")
    if not text.strip():
        problems.append(f"{source}: no text after the frontmatter")

    if problems:
        return None, problems
    metadata = DocumentMetadata(source=source, corpus=corpus_folder, audience=Audience(audience), last_updated=last_updated)
    return DocumentMessage(metadata=metadata, text=text), []


def _date_of(value: str | None) -> date | None:
    """The date of a `YYYY-MM-DD` value, or None when it is no such date."""
    if value is None or not _DATE_FORM.fullmatch(value):
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None
