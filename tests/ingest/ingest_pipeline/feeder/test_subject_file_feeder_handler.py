"""Tests of the feeder of the subject ingest, which reads and checks the subject file."""

import json
from pathlib import Path

import pytest

from rag_advanced.ingest.ingest_pipeline.feeder.subject_file_feeder_handler import (
    SubjectFileFeederHandler,
    SubjectFileFormatError,
)
from rag_advanced.ingest.ingest_pipeline.shared.messages.subject_entry import SubjectEntry
from rag_advanced.ingest.ingest_pipeline.shared.messages.subject_vocabulary_message import SubjectVocabularyMessage
from rag_advanced.settings import IngestDefaults, load_settings

REPOSITORY_ROOT = Path(__file__).parents[4]


def feeder_for(subject_file: Path) -> SubjectFileFeederHandler:
    return SubjectFileFeederHandler(
        IngestDefaults(
            source=subject_file.parent,
            subjects_source=subject_file,
            strategy="fixed_size",
            tagging_sector=0.04,
            tagging_min_subjects=3,
        )
    )


def write_subject_file(folder: Path, value: object) -> Path:
    path = folder / "subjects.json"
    path.write_text(json.dumps(value), encoding="utf-8")
    return path


def problems_of(subject_file: Path) -> tuple[str, ...]:
    with pytest.raises(SubjectFileFormatError) as caught:
        list(feeder_for(subject_file).produce())
    return caught.value.problems


def test_subject_file_feeder_handler_produce_returns_the_nine_subjects_of_the_real_file_in_order():
    messages = list(feeder_for(REPOSITORY_ROOT / "data" / "subjects.json").produce())
    assert len(messages) == 1
    assert isinstance(messages[0], SubjectVocabularyMessage)
    assert [entry.name for entry in messages[0].subjects] == list(load_settings(REPOSITORY_ROOT).subjects.names)
    assert messages[0].subjects[0] == SubjectEntry(
        name="pay_and_benefits", description="compensation, insurance, retirement, perks, allowances"
    )


def test_subject_file_feeder_handler_produce_returns_another_number_of_subjects_as_the_file_gives_them(tmp_path):
    # Neither name is one of [subjects]: the feeder does not compare them (decision vocabulary-check).
    subject_file = write_subject_file(
        tmp_path,
        [{"name": "travel", "description": "trips, expenses"}, {"name": "equipment", "description": "laptops, desks"}],
    )
    (message,) = feeder_for(subject_file).produce()
    assert message.subjects == (
        SubjectEntry(name="travel", description="trips, expenses"),
        SubjectEntry(name="equipment", description="laptops, desks"),
    )


def test_subject_file_feeder_handler_produce_refuses_a_missing_file(tmp_path):
    subject_file = tmp_path / "subjects.json"
    assert problems_of(subject_file) == (f"{subject_file}: cannot be read: No such file or directory",)


def test_subject_file_feeder_handler_produce_refuses_a_folder(tmp_path):
    subject_file = tmp_path / "subjects.json"
    subject_file.mkdir()
    assert problems_of(subject_file) == (f"{subject_file}: cannot be read: Is a directory",)


def test_subject_file_feeder_handler_produce_refuses_a_file_that_is_not_utf_8(tmp_path):
    subject_file = tmp_path / "subjects.json"
    subject_file.write_bytes(b'[{"name": "\xff"}]')
    (problem,) = problems_of(subject_file)
    assert problem.startswith(f"{subject_file}: cannot be read: 'utf-8' codec can't decode byte 0xff")


def test_subject_file_feeder_handler_produce_refuses_a_file_that_is_not_json(tmp_path):
    subject_file = tmp_path / "subjects.json"
    subject_file.write_text("name: pay_and_benefits", encoding="utf-8")
    assert problems_of(subject_file) == (f"{subject_file}: not JSON: Expecting value: line 1 column 1 (char 0)",)


def test_subject_file_feeder_handler_produce_refuses_json_that_is_not_a_list(tmp_path):
    subject_file = write_subject_file(tmp_path, {"name": "pay_and_benefits", "description": "compensation"})
    assert problems_of(subject_file) == (f"{subject_file}: the subjects are not a list",)


def test_subject_file_feeder_handler_produce_refuses_an_empty_list(tmp_path):
    subject_file = write_subject_file(tmp_path, [])
    assert problems_of(subject_file) == (f"{subject_file}: the list of subjects is empty",)


def test_subject_file_feeder_handler_produce_refuses_an_item_that_is_not_an_object(tmp_path):
    subject_file = write_subject_file(tmp_path, [{"name": "travel", "description": "trips"}, "equipment"])
    assert problems_of(subject_file) == (f"{subject_file}: item 2 is not an object",)


@pytest.mark.parametrize("missing_key", ["name", "description"])
def test_subject_file_feeder_handler_produce_refuses_an_item_without_a_key(tmp_path, missing_key):
    item = {"name": "travel", "description": "trips"}
    del item[missing_key]
    subject_file = write_subject_file(tmp_path, [item])
    assert problems_of(subject_file) == (f"{subject_file}: item 1 has no '{missing_key}'",)


def test_subject_file_feeder_handler_produce_refuses_an_item_with_another_key(tmp_path):
    subject_file = write_subject_file(tmp_path, [{"name": "travel", "description": "trips", "tags": ["money"]}])
    assert problems_of(subject_file) == (f"{subject_file}: item 1: key 'tags' is not allowed",)


@pytest.mark.parametrize("key", ["name", "description"])
def test_subject_file_feeder_handler_produce_refuses_a_value_that_is_not_a_text(tmp_path, key):
    item = {"name": "travel", "description": "trips", key: 5}
    subject_file = write_subject_file(tmp_path, [item])
    assert problems_of(subject_file) == (f"{subject_file}: item 1: '{key}' is not a text",)


@pytest.mark.parametrize("key", ["name", "description"])
def test_subject_file_feeder_handler_produce_refuses_a_value_of_nothing_but_spaces(tmp_path, key):
    item = {"name": "travel", "description": "trips", key: "  "}
    subject_file = write_subject_file(tmp_path, [item])
    assert problems_of(subject_file) == (f"{subject_file}: item 1: '{key}' is empty",)


def test_subject_file_feeder_handler_produce_refuses_a_repeated_name(tmp_path):
    subject_file = write_subject_file(
        tmp_path,
        [
            {"name": "pay_and_benefits", "description": "compensation"},
            {"name": "travel", "description": "trips"},
            {"name": "pay_and_benefits", "description": "perks"},
        ],
    )
    assert problems_of(subject_file) == (
        f"{subject_file}: item 3: name 'pay_and_benefits' is also the name of item 1",
    )


def test_subject_file_feeder_handler_produce_reports_every_problem_of_every_item_together(tmp_path):
    subject_file = write_subject_file(
        tmp_path,
        [{"name": "travel"}, "equipment", {"name": "travel", "description": " ", "tags": []}],
    )
    assert problems_of(subject_file) == (
        f"{subject_file}: item 1 has no 'description'",
        f"{subject_file}: item 2 is not an object",
        f"{subject_file}: item 3: key 'tags' is not allowed",
        f"{subject_file}: item 3: 'description' is empty",
        f"{subject_file}: item 3: name 'travel' is also the name of item 1",
    )


def test_subject_file_format_error_shows_one_line_per_problem():
    error = SubjectFileFormatError(["first problem", "second problem"])
    assert str(error) == "first problem\nsecond problem"
