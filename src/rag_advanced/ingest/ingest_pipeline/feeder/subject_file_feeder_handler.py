"""SubjectFileFeederHandler, which reads the subject file and checks it whole."""

import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from yapypl import FeederHandler

from rag_advanced.ingest.ingest_pipeline.shared.messages.subject_entry import SubjectEntry
from rag_advanced.ingest.ingest_pipeline.shared.messages.subject_vocabulary_message import SubjectVocabularyMessage
from rag_advanced.settings import IngestDefaults

_SUBJECT_KEYS = ("name", "description")


class SubjectFileFormatError(Exception):
    """The subject file cannot be read whole; one line per problem, "<file>: <what is wrong>"."""

    def __init__(self, problems: list[str]) -> None:
        super().__init__("\n".join(problems))
        self.problems = tuple(problems)


class SubjectFileFeederHandler(FeederHandler[SubjectVocabularyMessage]):
    """Gives one message with every subject of the subject file, after the whole file has been checked."""

    def __init__(self, ingest_defaults_settings: IngestDefaults) -> None:
        super().__init__(name="subject-file", description="reads the subjects of the subject file")
        self._subject_file = ingest_defaults_settings.subjects_source

    def produce(self) -> Iterator[SubjectVocabularyMessage]:
        """Read and check the whole file first; raise one SubjectFileFormatError, or yield one message."""
        subjects, problems = _read_subjects(self._subject_file)
        if problems:
            raise SubjectFileFormatError([f"{self._subject_file}: {problem}" for problem in problems])
        yield SubjectVocabularyMessage(subjects=subjects)


def _read_subjects(subject_file: Path) -> tuple[tuple[SubjectEntry, ...], list[str]]:
    """The subjects of the file and the problems of the file, each problem without the file's name."""
    try:
        text = subject_file.read_text(encoding="utf-8")
    except OSError as error:
        return (), [f"cannot be read: {error.strerror}"]
    except UnicodeDecodeError as error:
        return (), [f"cannot be read: {error}"]
    try:
        items = json.loads(text)
    except json.JSONDecodeError as error:
        return (), [f"not JSON: {error}"]
    if not isinstance(items, list):
        return (), ["the subjects are not a list"]
    if not items:
        return (), ["the list of subjects is empty"]

    subjects: list[SubjectEntry] = []
    problems: list[str] = []
    item_number_of_name: dict[str, int] = {}
    for item_number, item in enumerate(items, start=1):
        item_problems = _item_problems(item_number, item)
        name = item.get("name") if isinstance(item, dict) else None
        if _is_text(name):
            first = item_number_of_name.setdefault(name, item_number)
            if first != item_number:
                item_problems.append(f"item {item_number}: name {name!r} is also the name of item {first}")
        problems.extend(item_problems)
        if not item_problems:
            subjects.append(SubjectEntry(name=item["name"], description=item["description"]))
    return tuple(subjects), problems


def _item_problems(item_number: int, item: Any) -> list[str]:
    """The problems of one item but a repeated name, in the order of the checks."""
    if not isinstance(item, dict):
        return [f"item {item_number} is not an object"]
    problems = [f"item {item_number} has no {key!r}" for key in _SUBJECT_KEYS if key not in item]
    problems.extend(f"item {item_number}: key {key!r} is not allowed" for key in item if key not in _SUBJECT_KEYS)
    for key in _SUBJECT_KEYS:
        if key not in item:
            continue
        if not isinstance(item[key], str):
            problems.append(f"item {item_number}: {key!r} is not a text")
        elif not item[key].strip():
            problems.append(f"item {item_number}: {key!r} is empty")
    return problems


def _is_text(value: Any) -> bool:
    """Whether `value` is a text with something other than spaces, the form a name must have."""
    return isinstance(value, str) and bool(value.strip())
