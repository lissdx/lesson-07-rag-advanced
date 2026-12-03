"""Tests of the guard of the collections: the required name and the question for a production collection."""

import io

import pytest

from rag_advanced.db.collection_definition import CollectionKind
from rag_advanced.db.collection_guard import (
    PRODUCTION_COLLECTION_QUESTION,
    CollectionNotNamedError,
    confirm_collection_write,
    require_collection_name,
)
from rag_advanced.settings import Weaviate, WeaviateCollections

PRODUCTION_CHUNK_COLLECTION_NAME = "NovaOpsChunk"
PRODUCTION_SUBJECT_COLLECTION_NAME = "NovaOpsSubject"
PRODUCTION_WEAVIATE_SETTINGS = Weaviate(
    host="127.0.0.1",
    http_port=8080,
    grpc_port=50051,
    collections=WeaviateCollections(chunks=PRODUCTION_CHUNK_COLLECTION_NAME, subjects=PRODUCTION_SUBJECT_COLLECTION_NAME),
)
PRODUCTION_COLLECTION_NAMES = [PRODUCTION_CHUNK_COLLECTION_NAME, PRODUCTION_SUBJECT_COLLECTION_NAME]


class StubTerminalInput(io.StringIO):
    """Standard input that is a terminal, holding what is typed into it."""

    def isatty(self) -> bool:
        return True


@pytest.mark.parametrize(
    ("kind", "parameter_name"),
    [
        (CollectionKind.CHUNKS, "weaviate_collections_chunks"),
        (CollectionKind.SUBJECTS, "weaviate_collections_subjects"),
    ],
)
def test_require_collection_name_returns_the_name_given_for_the_kind(kind, parameter_name):
    given_parameters = {parameter_name: "TestOtherCollection", "strategy": "sentence_packing"}
    assert require_collection_name(given_parameters, kind) == "TestOtherCollection"


@pytest.mark.parametrize("kind", list(CollectionKind))
def test_require_collection_name_raises_without_the_name(kind):
    with pytest.raises(CollectionNotNamedError, match="--weaviate-collection is required"):
        require_collection_name({"strategy": "sentence_packing"}, kind)


def test_require_collection_name_raises_for_the_name_of_the_other_kind():
    with pytest.raises(CollectionNotNamedError):
        require_collection_name({"weaviate_collections_chunks": "TestOtherChunk"}, CollectionKind.SUBJECTS)


def test_confirm_collection_write_asks_nothing_for_another_collection(monkeypatch, capsys):
    monkeypatch.setattr("sys.stdin", StubTerminalInput(""))
    assert confirm_collection_write(PRODUCTION_WEAVIATE_SETTINGS, "TestOtherChunk") is True
    assert capsys.readouterr().err == ""


@pytest.mark.parametrize("collection_name", PRODUCTION_COLLECTION_NAMES)
@pytest.mark.parametrize("answer", ["yes\n", "  yes \n", "yes"])
def test_confirm_collection_write_goes_on_after_yes(monkeypatch, capsys, collection_name, answer):
    monkeypatch.setattr("sys.stdin", StubTerminalInput(answer))
    assert confirm_collection_write(PRODUCTION_WEAVIATE_SETTINGS, collection_name) is True
    question = PRODUCTION_COLLECTION_QUESTION.format(collection_name=collection_name)
    assert question == f"This is the production collection {collection_name}. Are you sure? (yes/no)"
    assert question in capsys.readouterr().err


@pytest.mark.parametrize("collection_name", PRODUCTION_COLLECTION_NAMES)
@pytest.mark.parametrize("answer", ["no\n", "\n", "Yes\n", "y\n", ""])
def test_confirm_collection_write_stops_on_any_other_answer(monkeypatch, collection_name, answer):
    monkeypatch.setattr("sys.stdin", StubTerminalInput(answer))
    assert confirm_collection_write(PRODUCTION_WEAVIATE_SETTINGS, collection_name) is False


@pytest.mark.parametrize("collection_name", PRODUCTION_COLLECTION_NAMES)
def test_confirm_collection_write_stops_without_a_terminal_and_asks_nothing(monkeypatch, capsys, collection_name):
    monkeypatch.setattr("sys.stdin", io.StringIO("yes\n"))
    assert confirm_collection_write(PRODUCTION_WEAVIATE_SETTINGS, collection_name) is False
    error_output = capsys.readouterr().err
    assert "Are you sure" not in error_output
    assert "no terminal" in error_output
    assert collection_name in error_output
