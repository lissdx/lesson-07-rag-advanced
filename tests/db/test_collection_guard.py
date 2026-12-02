"""Tests of the guard of the collections: the required name and the question for the production collection."""

import io

import pytest

from rag_advanced.db.collection_guard import (
    PRODUCTION_COLLECTION_QUESTION,
    CollectionNotNamedError,
    confirm_collection_write,
    require_collection_name,
)

PRODUCTION_COLLECTION_NAME = "NovaOpsChunk"


class StubTerminalInput(io.StringIO):
    """Standard input that is a terminal, holding what is typed into it."""

    def isatty(self) -> bool:
        return True


def test_require_collection_name_returns_the_given_name():
    given_parameters = {"weaviate_collection": "TestOtherChunk", "strategy": "sentence_packing"}
    assert require_collection_name(given_parameters) == "TestOtherChunk"


def test_require_collection_name_raises_without_the_name():
    with pytest.raises(CollectionNotNamedError, match="--weaviate-collection is required"):
        require_collection_name({"strategy": "sentence_packing"})


def test_confirm_collection_write_asks_nothing_for_another_collection(monkeypatch, capsys):
    monkeypatch.setattr("sys.stdin", StubTerminalInput(""))
    assert confirm_collection_write("TestOtherChunk", PRODUCTION_COLLECTION_NAME) is True
    assert capsys.readouterr().err == ""


@pytest.mark.parametrize("answer", ["yes\n", "  yes \n", "yes"])
def test_confirm_collection_write_goes_on_after_yes(monkeypatch, capsys, answer):
    monkeypatch.setattr("sys.stdin", StubTerminalInput(answer))
    assert confirm_collection_write(PRODUCTION_COLLECTION_NAME, PRODUCTION_COLLECTION_NAME) is True
    question = PRODUCTION_COLLECTION_QUESTION.format(collection_name=PRODUCTION_COLLECTION_NAME)
    assert question == "This is the production collection NovaOpsChunk. Are you sure? (yes/no)"
    assert question in capsys.readouterr().err


@pytest.mark.parametrize("answer", ["no\n", "\n", "Yes\n", "y\n", ""])
def test_confirm_collection_write_stops_on_any_other_answer(monkeypatch, answer):
    monkeypatch.setattr("sys.stdin", StubTerminalInput(answer))
    assert confirm_collection_write(PRODUCTION_COLLECTION_NAME, PRODUCTION_COLLECTION_NAME) is False


def test_confirm_collection_write_stops_without_a_terminal_and_asks_nothing(monkeypatch, capsys):
    monkeypatch.setattr("sys.stdin", io.StringIO("yes\n"))
    assert confirm_collection_write(PRODUCTION_COLLECTION_NAME, PRODUCTION_COLLECTION_NAME) is False
    error_output = capsys.readouterr().err
    assert "Are you sure" not in error_output
    assert "no terminal" in error_output
    assert PRODUCTION_COLLECTION_NAME in error_output
