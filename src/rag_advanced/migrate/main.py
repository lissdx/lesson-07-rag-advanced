"""The command migrate: creates a missing chunk collection, leaves a matching one, never changes a differing one.

    uv run migrate                                                 # run by make setup and make migrate
    uv run migrate --weaviate-collection <name>                    # another collection, such as an experiment's
    uv run migrate --recreate --weaviate-collection <name>         # run by hand only: deletes the collection

Without --weaviate-collection it works on the production collection, the one
`collection` of [weaviate] names. --recreate needs the collection named, and
for the production collection it first asks whether you are sure. It needs no
secret and calls no model.
"""

import argparse
import sys
import tomllib

from pydantic import ValidationError

from rag_advanced.db.chunk_database import ChunkDatabase, DatabaseUnavailableError
from rag_advanced.db.collection_definition import CollectionStateKind
from rag_advanced.db.collection_guard import (
    NOT_CONFIRMED,
    CollectionNotNamedError,
    confirm_collection_write,
    require_collection_name,
)
from rag_advanced.db.collection_hints import differing_collection_note
from rag_advanced.settings import apply_parameters, load_settings


def main() -> int:
    arguments = _parse_arguments()
    recreate = arguments.pop("recreate", False)
    if recreate:
        try:
            require_collection_name(arguments)
        except CollectionNotNamedError as error:
            print(error, file=sys.stderr)
            return 1
    try:
        file_settings = load_settings()
        settings = apply_parameters(file_settings, "migrate", arguments)
    except (FileNotFoundError, tomllib.TOMLDecodeError, ValidationError) as error:
        print(f"settings: {error}", file=sys.stderr)
        return 1
    if recreate and not confirm_collection_write(settings.weaviate.collection, file_settings.weaviate.collection):
        print(NOT_CONFIRMED, file=sys.stderr)
        return 1
    try:
        with ChunkDatabase(settings.weaviate) as database:
            return migrate_collection(database, recreate)
    except DatabaseUnavailableError as error:
        print(f"{error}\nRun: make weaviate-up", file=sys.stderr)
        return 1


def migrate_collection(database: ChunkDatabase, recreate: bool) -> int:
    """Act on the collection state; return the exit code."""
    state = database.check_collection()
    name = state.collection_name
    if recreate:
        if state.kind is not CollectionStateKind.MISSING:
            database.delete_collection()
            print(f"deleted collection {name}")
        database.create_collection()
        print(f"created collection {name}")
        return 0
    match state.kind:
        case CollectionStateKind.MISSING:
            database.create_collection()
            print(f"created collection {name}")
            return 0
        case CollectionStateKind.MATCHING:
            print(f"collection {name} matches the definition; nothing to do")
            return 0
        case CollectionStateKind.DIFFERING:
            print(f"{state.message}\n{differing_collection_note(name)}", file=sys.stderr)
            return 1


def _parse_arguments() -> dict[str, object]:
    """The given parameters only: argparse leaves out the ones not given."""
    parser = argparse.ArgumentParser(
        prog="migrate",
        description="Create the chunk collection in Weaviate from its definition when it is missing.",
        argument_default=argparse.SUPPRESS,
    )
    parser.add_argument(
        "--recreate",
        action="store_true",
        help="delete the collection with all its chunks and create it anew; run by hand only; "
        "needs --weaviate-collection",
    )
    parser.add_argument(
        "--weaviate-collection",
        help="the collection to work on ([weaviate] collection); without it, the production collection",
    )
    return vars(parser.parse_args())
